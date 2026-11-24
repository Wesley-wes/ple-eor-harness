"""流式模型客户端：支持前缀缓存、思维签名透传、多模态视觉管理与容错重试。

在官方 `custom-openai` 稳态协议底座上增强：
1. 严格剥离 `_ple_*` 等内部元数据字段，避免 `drop_params: false` 的严格网关报 400；
2. 正确处理图片 `image_url` 的 Token 估算（固定折算）与旧图自动淘汰；
3. 支持分阶段调节 `reasoning_effort`（重求解 vs 轻收尾），并在模型拒绝图片或特定参数时自动降级。
"""

from __future__ import annotations

import asyncio
import json
import re
import types
from typing import Any, Awaitable, Callable

import openai

from config import (
    CONTEXT_FULL_RE,
    IMAGE_UNSUPPORTED_RE,
    PROMPT_RE,
    RESPONSES_ONLY_RE,
    UNSUPPORTED_RE,
    WINDOW_RE,
    HarnessConfig,
)
import taskbridge

# 流式 delta 中需要显式累加而不是覆盖的标准字段集合；其余 provider 字段（如 Gemini
# 的 extra_content.google.thought_signature 或 Claude 的 thinking_blocks）原样合并保留。
CALL_FIELDS = {"index", "id", "type", "function"}
FUNCTION_FIELDS = {"name", "arguments"}
DELTA_FIELDS = {
    "role",
    "content",
    "tool_calls",
    "function_call",
    "refusal",
    "audio",
    "annotations",
    "reasoning_content",
    "reasoning",
}

BAD_REQUEST = frozenset({
    "invalid_request_error",
    "context_length_exceeded",
    "invalid_value",
    "invalid_prompt",
})


class OutOfTime(Exception):
  """重试等待将超出时间预算时抛出。"""


class CutOff(asyncio.TimeoutError):
  """流式生成触及单步保留截止时间时抛出。"""


class StreamBadRequest(openai.OpenAIError):
  """SSE 流内返回不可直接重试的 400 等价错误时抛出。"""


class StreamCut(openai.OpenAIError):
  """SSE 流在未收到 finish_reason 前意外中断时抛出。"""


def clip(text: str, limit: int) -> str:
  """若字符串超过 `limit`，则保留前 2/3 与后 1/3 并在中间截断。"""
  if len(text) <= limit:
    return text
  head = limit * 2 // 3
  return (
      f"{text[:head]}\n[... {len(text) - limit} characters cut"
      f" ...]\n{text[-(limit - head):]}"
  )


def visible(text: str | None) -> str:
  """移除模型正文里内联的 `<think>...</think>` 块并去除首尾空白。"""
  return re.sub(r"<think>.*?(</think>|$)", "", text or "", flags=re.S).strip()


def parse_arguments(call: dict[str, Any]) -> dict[str, Any] | str:
  """解析工具调用参数为字典，非法时改写为 `"{}"` 并返回纠错提示。"""

  def _reject(constant: str) -> None:
    raise ValueError(f"{constant} is not valid JSON")

  try:
    args = json.loads(call["arguments"] or "{}", parse_constant=_reject)
    if not isinstance(args, dict):
      raise ValueError("the arguments must be a JSON object")
    call["arguments"] = (
        json.dumps(args, ensure_ascii=False)
        .encode("utf-8", "replace")
        .decode("utf-8")
    )
    return args
  except ValueError as exc:
    call["arguments"] = "{}"
    return (
        f"error: the arguments are not a valid JSON object ({exc}); send the"
        " call again"
    )


def extra_fields(part: Any, known: set[str]) -> dict[str, Any]:
  """从流式 Pydantic delta 对象中提取 `known` 之外的非空扩展字段。"""
  fields = getattr(part, "model_extra", None) or {}
  return {k: v for k, v in fields.items() if k not in known and v is not None}


def thinking_blocks(
    blocks: list[dict[str, Any]], new: list[Any]
) -> list[dict[str, Any]]:
  """按块合并 Claude 流式 `thinking_blocks` 增量并保留加密块与签名。"""
  out = [dict(b) for b in blocks]
  for b in new:
    if not isinstance(b, dict):
      continue
    last = out[-1] if out else None
    if (
        last is None
        or last.get("signature")
        or last.get("data")
        or b.get("data")
        or last.get("type") != b.get("type")
    ):
      out.append(dict(b))
      continue
    last["thinking"] = (last.get("thinking") or "") + (b.get("thinking") or "")
    if b.get("signature"):
      last["signature"] = b["signature"]
  return out


def merged(old: Any, new: Any, key: str = "") -> Any:
  """递归合并流式扩展字段，保留字典/列表结构。"""
  if key == "thinking_blocks" and isinstance(new, list):
    return thinking_blocks(old if isinstance(old, list) else [], new)
  if isinstance(old, dict) and isinstance(new, dict):
    return {**old, **{k: merged(old.get(k), v, k) for k, v in new.items()}}
  if isinstance(old, list) and isinstance(new, list):
    return old + new
  return new


def signed(block: Any) -> bool:
  """判断 Claude 思考块是否已携带合法签名或加密 `data`。"""
  return isinstance(block, dict) and bool(
      block.get("signature") or block.get("data")
  )


def drop_thinking(
    message: dict[str, Any], unless: Callable[[Any], bool] = lambda block: False
) -> dict[str, Any]:
  """过滤未完成的 Claude `thinking_blocks`，避免后续回合被网关拒收。"""
  if isinstance(message.get("thinking_blocks"), list):
    message["thinking_blocks"] = [
        b for b in message["thinking_blocks"] if unless(b)
    ]
  fields = message.get("provider_specific_fields")
  if isinstance(fields, dict) and isinstance(
      fields.get("thinking_blocks"), list
  ):
    message["provider_specific_fields"] = {
        **fields,
        "thinking_blocks": [b for b in fields["thinking_blocks"] if unless(b)],
    }
  return message


def stream_error(error: Any) -> openai.OpenAIError:
  """将 SSE 流内错误对象分类为 `StreamBadRequest` 或可重试的 `StreamCut`。"""

  def _field(name: str) -> Any:
    if isinstance(error, dict):
      return error.get(name)
    return getattr(error, name, None)

  message = str(_field("message") or "")
  named = {_field("type"), _field("code")} & BAD_REQUEST
  if named or CONTEXT_FULL_RE.search(message):
    return StreamBadRequest(message)
  return StreamCut(f"the stream reported an error: {message}")


def make_visual_message(label: str, data_uri: str) -> dict[str, Any]:
  """构造带内部标记的多模态看图消息，便于后续淘汰回收。

  Args:
    label: 图片定位标签（如路径、页码、裁剪框）。
    data_uri: `data:image/...;base64,...` 字符串。

  Returns:
    符合 OpenAI Chat Completions 多模态格式的用户消息字典。
  """
  return {
      "role": "user",
      "_ple_visual": True,
      "_ple_label": label,
      "content": [
          {"type": "text", "text": f"[Visual Inspection Attachment: {label}]"},
          {"type": "image_url", "image_url": {"url": data_uri}},
      ],
  }


def _has_image_url(msg: dict[str, Any]) -> bool:
  """判断一条消息是否包含 `image_url` 内容块。"""
  content = msg.get("content")
  if not isinstance(content, list):
    return False
  return any(
      isinstance(part, dict) and part.get("type") == "image_url"
      for part in content
  )


def prune_old_images(messages: list[dict[str, Any]], keep_recent: int) -> int:
  """原地淘汰较早的多模态图片块，只保留最近 `keep_recent` 张原图。

  Args:
    messages: 对话消息列表（原地修改）。
    keep_recent: 允许保留的最近看图消息数量；<=0 时清空所有图片。

  Returns:
    本次被替换降级为文本占位符的图片消息数量。
  """
  visual_indices = [
      idx
      for idx, msg in enumerate(messages)
      if msg.get("_ple_visual") or _has_image_url(msg)
  ]
  if keep_recent > 0:
    to_prune = visual_indices[:-keep_recent]
  else:
    to_prune = visual_indices
  pruned = 0
  for idx in to_prune:
    msg = messages[idx]
    label = msg.get("_ple_label") or "earlier visual attachment"
    msg["content"] = (
        f"[Visual attachment omitted to save context: {label}; call"
        " inspect_visual again if needed]"
    )
    msg["_ple_visual"] = False
    pruned += 1
  return pruned


def sanitize_and_mark(
    messages: list[dict[str, Any]], cache_mark: bool
) -> list[dict[str, Any]]:
  """清洗内部元数据键，并在需要时为 Claude 添加首尾 `cache_control` 断点。

  Args:
    messages: 原始对话消息列表。
    cache_mark: 是否为 Claude 注入 `ephemeral` 前缀缓存断点。

  Returns:
    可直接发送给模型 API 的安全副本列表。
  """
  cleaned: list[dict[str, Any]] = []
  for msg in messages:
    item = {k: v for k, v in msg.items() if not k.startswith("_")}
    if isinstance(item.get("content"), list):
      item["content"] = [
          {k: v for k, v in part.items() if not k.startswith("_")}
          if isinstance(part, dict)
          else part
          for part in item["content"]
      ]
    cleaned.append(item)

  if not cache_mark or not cleaned:
    return cleaned

  cache = {"type": "ephemeral"}
  for idx in {0, len(cleaned) - 1}:
    msg = cleaned[idx]
    content = msg.get("content")
    if isinstance(content, str) and content:
      cleaned[idx] = {
          **msg,
          "content": [{"type": "text", "text": content, "cache_control": cache}],
      }
    elif isinstance(content, list) and content:
      parts = list(content)
      if isinstance(parts[-1], dict):
        parts[-1] = {**parts[-1], "cache_control": cache}
        cleaned[idx] = {**msg, "content": parts}
      else:
        cleaned[idx] = {**msg, "cache_control": cache}
    else:
      cleaned[idx] = {**msg, "cache_control": cache}
  return cleaned


def estimate_messages_tokens(
    messages: list[dict[str, Any]], image_token_estimate: int = 1600
) -> int:
  """按字符数估算提示词 Token，但对 Base64 图片按固定配额计费以免误压缩。"""
  total = 0
  for msg in messages:
    clean = {
        k: v
        for k, v in msg.items()
        if k != "output_items" and not k.startswith("_")
    }
    content = clean.get("content")
    if isinstance(content, list):
      envelope = {k: v for k, v in clean.items() if k != "content"}
      total += len(json.dumps(envelope, ensure_ascii=False)) // 4
      for part in content:
        if isinstance(part, dict) and part.get("type") == "image_url":
          total += image_token_estimate
        else:
          total += len(json.dumps(part, ensure_ascii=False)) // 4
    else:
      total += len(json.dumps(clean, ensure_ascii=False)) // 4
  return total


def response_input(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
  """将 Chat Completions 对话列表转换为 GPT-6 Responses API 输入项。"""
  items: list[dict[str, Any]] = []
  for raw in messages:
    m = {k: v for k, v in raw.items() if not k.startswith("_")}
    if m["role"] == "tool":
      items.append({
          "type": "function_call_output",
          "call_id": m["tool_call_id"],
          "output": m["content"],
      })
    elif m["role"] != "assistant":
      content = m["content"]
      if isinstance(content, list):
        converted = []
        for part in content:
          if isinstance(part, dict) and part.get("type") == "text":
            converted.append({"type": "input_text", "text": part.get("text", "")})
          elif isinstance(part, dict) and part.get("type") == "image_url":
            url = (part.get("image_url") or {}).get("url", "")
            if url:
              converted.append({"type": "input_image", "image_url": url})
        items.append({"role": m["role"], "content": converted or ""})
      else:
        items.append({"role": m["role"], "content": content})
    elif "output_items" in m:
      calls = iter(m.get("tool_calls") or [])
      for item in m["output_items"]:
        call = next(calls, None) if item.get("type") == "function_call" else None
        if call:
          item = {
              **item,
              "call_id": call["id"],
              "name": call["function"]["name"],
              "arguments": call["function"]["arguments"],
          }
        items.append(item)
    else:
      if m.get("content"):
        items.append({"role": "assistant", "content": m["content"]})
      items.extend(
          {
              "type": "function_call",
              "call_id": c["id"],
              "name": c["function"]["name"],
              "arguments": c["function"]["arguments"],
          }
          for c in m.get("tool_calls") or []
      )
  return items


def chat_usage(usage: Any) -> Any:
  """将 Responses API 的 usage 对象统一映射到 Chat Completions 结构。"""
  if usage is None:
    return None
  details = getattr(usage, "input_tokens_details", None)
  return types.SimpleNamespace(
      prompt_tokens=getattr(usage, "input_tokens", 0) or 0,
      completion_tokens=getattr(usage, "output_tokens", 0) or 0,
      prompt_tokens_details=types.SimpleNamespace(
          cached_tokens=getattr(details, "cached_tokens", 0) or 0
      ),
  )


class Reply:
  """累积流式模型返回的文本、推理过程、工具调用和厂商签名字段。"""

  def __init__(self) -> None:
    self.text = ""
    self.reasoning = ""
    self.calls: dict[int, dict[str, Any]] = {}
    self.usage: Any = None
    self.finish: str | None = None
    self.extra: dict[str, Any] = {}
    self._by_index: dict[Any, int] = {}
    self._by_id: dict[str, int] = {}
    self._last: int | None = None

  def add_call(self, part: Any) -> None:
    """将单个流式工具调用增量合并进 `self.calls`。"""
    index = getattr(part, "index", None)
    call_id = getattr(part, "id", None) or ""
    function = getattr(part, "function", None)
    name = (getattr(function, "name", None) or "") if function else ""
    key = self._by_index.get(index) if index is not None else None
    if (
        key is not None
        and call_id
        and self.calls[key]["id"] not in ("", call_id)
    ):
      key = None
    if (
        key is not None
        and not call_id
        and name
        and self._another_call(self.calls[key], name)
    ):
      key = None
    if key is None and call_id:
      key = self._by_id.get(call_id)
    if (
        key is None
        and index is None
        and not call_id
        and self._last is not None
        and not (name and self._another_call(self.calls[self._last], name))
    ):
      key = self._last
    if key is None:
      key = len(self.calls)
      self.calls[key] = {
          "id": "",
          "name": "",
          "arguments": "",
          "extra": {},
          "function_extra": {},
      }
    if index is not None:
      self._by_index[index] = key
    if call_id:
      self._by_id[call_id] = key
    call = self.calls[key]
    call["id"] = call["id"] or call_id
    call["name"] = call["name"] or name
    call["arguments"] += (
        (getattr(function, "arguments", None) or "") if function else ""
    )
    call["extra"] = merged(call["extra"], extra_fields(part, CALL_FIELDS))
    if function:
      call["function_extra"] = merged(
          call["function_extra"], extra_fields(function, FUNCTION_FIELDS)
      )
    self._last = key

  @staticmethod
  def _another_call(call: dict[str, Any], name: str) -> bool:
    """判断无 `id` 的增量是否标志着另一个独立工具调用开始。"""
    if not call["name"]:
      return False
    if name != call["name"]:
      return True
    try:
      return isinstance(json.loads(call["arguments"]), dict)
    except ValueError:
      return False

  def message(self) -> dict[str, Any]:
    """构建写回对话历史的标准 assistant 消息字典（剔除未签名思考块）。"""
    message: dict[str, Any] = {
        **self.extra,
        "role": "assistant",
        "content": self.text or None,
    }
    if self.calls:
      message["tool_calls"] = [
          {
              **c["extra"],
              "id": c["id"],
              "type": "function",
              "function": {
                  **c["function_extra"],
                  "name": c["name"],
                  "arguments": c["arguments"],
              },
          }
          for c in self.calls.values()
      ]
    if self.reasoning:
      message["reasoning_content"] = self.reasoning
    return drop_thinking(message, unless=signed)


class LLMClient:
  """面向 PLE 网关的流式客户端，负责重试、参数自适应、上下文估算与图片管理。"""

  def __init__(
      self,
      session: taskbridge.Session,
      cfg: HarnessConfig,
      client: Any | None = None,
  ) -> None:
    self.session = session
    self.cfg = cfg
    self.client = client or openai.AsyncOpenAI(
        base_url=cfg.base_url,
        api_key=cfg.api_key,
        max_retries=0,
        timeout=cfg.request_timeout_sec,
    )
    self.output_ceiling = cfg.max_output_tokens
    self.max_output = self.output_ceiling
    self.context_window: int | None = None
    self.prompt_tokens = 0
    self.token_limit = "max_completion_tokens"
    self.effort_enabled = True
    self.responses = cfg.use_responses_api
    self.vision_enabled = True

  def room(self) -> int | None:
    """计算已知上下文窗口中除当前 prompt 外剩余的输出空间。"""
    if not self.context_window:
      return None
    return (
        self.context_window
        - self.prompt_tokens
        - self.cfg.context_margin_tokens
    )

  def output_limit(self) -> int:
    """计算下一次请求应声明的最大输出 Token 数。"""
    room = self.room()
    if room is None:
      return self.output_ceiling
    return max(self.cfg.min_output_tokens, min(self.output_ceiling, room))

  def compact_at(self) -> int:
    """计算触发上下文压缩的输入 Token 阈值。"""
    if not self.context_window:
      return self.cfg.compact_at_tokens
    room = min(self.output_ceiling, self.context_window // 2)
    return max(
        self.context_window // 4,
        min(
            self.cfg.compact_at_tokens,
            self.context_window - room - self.cfg.context_margin_tokens,
        ),
    )

  def estimate_prompt_tokens(self, messages: list[dict[str, Any]]) -> int:
    """估算 `messages` 的 Token 数（图片按固定配额折算）。"""
    return estimate_messages_tokens(messages, self.cfg.image_token_estimate)

  async def report(self, reply: Reply) -> None:
    """向评测器上报单次模型调用的 Token 消耗。"""
    usage = reply.usage
    if usage is None:
      return
    cached = (
        getattr(
            getattr(usage, "prompt_tokens_details", None), "cached_tokens", 0
        )
        or 0
    )
    await self.session.usage(
        self.cfg.model_name,
        getattr(usage, "prompt_tokens", 0) or 0,
        getattr(usage, "completion_tokens", 0) or 0,
        cached,
    )

  async def record(self, reply: Reply, messages: list[dict[str, Any]]) -> None:
    """更新 `self.prompt_tokens` 并上报使用量。"""
    if reply.usage is None:
      self.prompt_tokens = self.estimate_prompt_tokens(messages)
      return
    self.prompt_tokens = getattr(reply.usage, "prompt_tokens", 0) or 0
    await self.report(reply)

  async def complete(
      self,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      *,
      tool_choice: str = "auto",
      reserve: float,
      head: str | None = None,
      effort_override: str | None = None,
      on_context_full: Callable[[bool], Awaitable[bool]] | None = None,
  ) -> Reply:
    """执行带预算感知重试和 400 自动降级的流式模型请求。"""
    waits = iter(self.cfg.retry_waits)
    effort = effort_override or self.cfg.effort_heavy
    while True:
      keep_imgs = (
          self.cfg.keep_recent_images if self.vision_enabled else 0
      )
      prune_old_images(messages, keep_imgs)
      try:
        reply = await self.stream(
            messages,
            tools,
            tool_choice,
            reserve,
            head=head,
            effort=effort,
        )
        if reply.finish is None:
          raise StreamCut("the stream ended without a finish reason")
        await self.record(reply, messages)
        return reply
      except openai.APIStatusError as exc:
        if exc.status_code == 400 and await self.remedy(
            str(exc), messages, on_context_full
        ):
          continue
        if not (exc.status_code in (408, 409, 429) or exc.status_code >= 500):
          raise
        failure: Exception = exc
      except StreamBadRequest as exc:
        if await self.remedy(str(exc), messages, on_context_full):
          continue
        raise
      except (openai.APIError, StreamCut) as exc:
        failure = exc

      wait = next(waits, None)
      if wait is None:
        raise failure
      left = self.session.time_left()
      if left is not None and left - wait < reserve:
        await self.session.log(
            f"model call failed ({str(failure)[:300]}); no time left to wait"
            f" {wait}s"
        )
        raise OutOfTime(str(failure)[:300]) from failure
      await self.session.log(
          f"model call failed ({str(failure)[:300]}); retrying in {wait}s"
      )
      await asyncio.sleep(wait)

  async def stream(
      self,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str,
      reserve: float,
      *,
      head: str | None = None,
      effort: str | None = None,
  ) -> Reply:
    """发起单次流式补全并在距离任务截止 `reserve` 秒时及时切断。"""
    left = self.session.time_left()
    self.max_output = self.output_limit()
    reply = Reply()
    effort_kwargs = (
        {"reasoning_effort": effort or self.cfg.effort_heavy}
        if self.effort_enabled
        else {}
    )

    async def _read() -> None:
      if self.responses:
        await self._respond(
            reply, messages, tools, tool_choice, effort_kwargs.get("reasoning_effort")
        )
        return
      sent_messages = sanitize_and_mark(messages, self.cfg.cache_mark)
      kwargs: dict[str, Any] = {
          "model": self.cfg.model_name,
          "messages": sent_messages,
          "tool_choice": tool_choice,
          "stream": True,
          "stream_options": {"include_usage": True},
          **effort_kwargs,
          self.token_limit: self.max_output,
      }
      if tools:
        kwargs["tools"] = tools
      stream = await self.client.chat.completions.create(**kwargs)
      async for chunk in stream:
        reply.usage = getattr(chunk, "usage", None) or reply.usage
        choices = getattr(chunk, "choices", None)
        if not choices:
          continue
        choice = choices[0]
        delta = choice.delta
        reply.finish = getattr(choice, "finish_reason", None) or reply.finish
        reply.text += getattr(delta, "content", None) or ""
        reply.reasoning += (
            getattr(delta, "reasoning_content", None)
            or getattr(delta, "reasoning", None)
            or ""
        )
        reply.extra = merged(reply.extra, extra_fields(delta, DELTA_FIELDS))
        for part in getattr(delta, "tool_calls", None) or []:
          reply.add_call(part)

    timeout = None if left is None else max(0.1, left - reserve)
    try:
      await asyncio.wait_for(_read(), timeout)
    except (asyncio.TimeoutError, asyncio.CancelledError) as exc:
      if head is not None:
        self.session.final_message = (
            visible(head + reply.text) or self.session.final_message
        )
      if isinstance(exc, asyncio.CancelledError):
        raise
      raise CutOff() from None
    except openai.APIError as exc:
      said = {
          "message": getattr(exc, "message", None) or str(exc),
          "type": getattr(exc, "type", None),
          "code": getattr(exc, "code", None),
      }
      if isinstance(exc, openai.APIStatusError) or isinstance(
          stream_error(said), StreamCut
      ):
        raise
      raise StreamBadRequest(said["message"]) from exc

    for n, call in reply.calls.items():
      call["id"] = call["id"] or f"call_{n}_{len(messages)}"
      call["name"] = call["name"].split("<|")[0].strip()
    return reply

  async def _respond(
      self,
      reply: Reply,
      messages: list[dict[str, Any]],
      tools: list[dict[str, Any]],
      tool_choice: str,
      effort: str | None,
  ) -> None:
    """面向 OpenAI GPT-6 的 Responses API 流式调用分支。"""
    kwargs: dict[str, Any] = {
        "model": self.cfg.model_name,
        "input": response_input(messages),
        "tools": [
            {"type": "function", **t["function"], "strict": False}
            for t in tools
        ],
        "tool_choice": tool_choice,
        "stream": True,
        "store": False,
        "include": ["reasoning.encrypted_content"],
        "max_output_tokens": self.max_output,
    }
    if effort:
      kwargs["reasoning"] = {"effort": effort}
    stream = await self.client.responses.create(**kwargs)
    async for event in stream:
      kind = getattr(event, "type", "")
      if kind == "response.output_text.delta":
        reply.text += getattr(event, "delta", None) or ""
      elif kind in ("error", "response.failed"):
        raise stream_error(
            getattr(getattr(event, "response", None), "error", None) or event
        )
      elif kind in ("response.completed", "response.incomplete"):
        done = event.response
        items = [i.model_dump(exclude_none=True) for i in done.output or []]
        reply.extra = {"output_items": items}
        reply.text = "".join(
            part.get("text", "")
            for item in items
            if item.get("type") == "message"
            for part in item.get("content") or []
            if part.get("type") == "output_text"
        )
        for item in items:
          if item.get("type") == "function_call":
            reply.calls[len(reply.calls)] = {
                "id": item.get("call_id") or "",
                "name": item.get("name") or "",
                "arguments": item.get("arguments") or "",
                "extra": {},
                "function_extra": {},
            }
        reply.usage = chat_usage(done.usage)
        reason = getattr(done.incomplete_details, "reason", None)
        if kind == "response.completed":
          reply.finish = "tool_calls" if reply.calls else "stop"
        else:
          reply.finish = reason if reason == "content_filter" else "length"

  async def remedy(
      self,
      error: str,
      messages: list[dict[str, Any]],
      on_context_full: Callable[[bool], Awaitable[bool]] | None,
  ) -> bool:
    """根据网关 400 错误动态降级参数或触发压缩/剥图重试。"""
    if self.vision_enabled and IMAGE_UNSUPPORTED_RE.search(error):
      self.vision_enabled = False
      pruned = prune_old_images(messages, 0)
      await self.session.log(
          f"vision rejected by model ({error[:120]}); pruned {pruned} image(s)"
          " and disabled vision"
      )
      return pruned > 0

    if CONTEXT_FULL_RE.search(error):
      sent, measured = self.max_output, self._learn_context(error)
      if (
          measured
          and (self.room() or 0) >= self.cfg.min_output_tokens
          and self.output_limit() < sent
      ):
        return True
      if on_context_full is not None and await on_context_full(True):
        return True
      return not measured and self.output_limit() < sent

    return (
        self._use_responses(error)
        or self._use_max_tokens(error)
        or self._drop_effort(error)
        or self._shrink_output(error)
    )

  def _use_responses(self, error: str) -> bool:
    """遇到要求改走 `/v1/responses` 的错误时自动切换端点模式。"""
    if self.responses or not RESPONSES_ONLY_RE.search(error):
      return False
    self.responses = True
    return True

  def _use_max_tokens(self, error: str) -> bool:
    """若接口不支持 `max_completion_tokens`，降级改用 `max_tokens`。"""
    if (
        self.token_limit != "max_completion_tokens"
        or "max_completion_tokens" not in error
        or not UNSUPPORTED_RE.search(error)
    ):
      return False
    self.token_limit = "max_tokens"
    return True

  def _drop_effort(self, error: str) -> bool:
    """若接口不支持 `reasoning_effort`，移除该参数后重试。"""
    if not self.effort_enabled or not re.search(r"reasoning[._]effort", error):
      return False
    self.effort_enabled = False
    return True

  def _shrink_output(self, error: str) -> bool:
    """若接口抱怨输出上限过大，解析最大允许值并收缩 `output_ceiling`。"""
    if UNSUPPORTED_RE.search(error):
      return False
    limit = re.search(r"(\d+)\s*\(exclusive\)", error)
    stated = re.search(
        r"at most (\d+)|(\d+), which is the maximum|maximum (?:allowed"
        r" )?(?:number of )?(?:output|completion) tokens (?:is |of )?(\d+)",
        error,
        re.I,
    )
    if limit:
      new = int(limit.group(1)) - 1
    elif stated:
      new = int(next(g for g in stated.groups() if g))
    elif re.search(
        r"max_?(completion_)?tokens|maxOutputTokens|output tokens", error, re.I
    ):
      new = self.max_output // 2
    else:
      return False
    if new >= self.max_output or new < self.cfg.min_output_tokens:
      return False
    self.output_ceiling = new
    return True

  def _learn_context(self, error: str) -> bool:
    """从上下文超限报错中解析真实窗口上限与当前 prompt 长度。"""
    window, prompt = WINDOW_RE.search(error), PROMPT_RE.search(error)
    if window:
      self.context_window = int(next(g for g in window.groups() if g))
    if prompt:
      self.prompt_tokens = int(next(g for g in prompt.groups() if g))
    return bool(prompt and self.context_window)
