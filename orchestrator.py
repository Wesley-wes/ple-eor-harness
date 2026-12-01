"""四阶段工程编排器：零 Token 启动勘察 + 求解 + 确定性门控 + 独立总工复核。"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Callable

import openai

from config import HarnessConfig, load_config
from llm_client import (
    CutOff,
    LLMClient,
    OutOfTime,
    StreamCut,
    clip,
    make_visual_message,
    parse_arguments,
    visible,
)
from prompts import (
    FAST_WORKER_SYSTEM,
    SUMMARY_COMPACT_PROMPT,
    VERIFIER_SYSTEM,
    WORKER_SYSTEM,
)
import taskbridge
from tools import ToolRegistry


class ConversationRunner:
  """驱动单个角色（Worker 或独立 Verifier）在预算内执行工具调用闭环。"""

  def __init__(
      self,
      session: taskbridge.Session,
      cfg: HarnessConfig,
      llm: LLMClient,
      tools: ToolRegistry,
      messages: list[dict[str, Any]],
  ) -> None:
    self.session = session
    self.cfg = cfg
    self.llm = llm
    self.tools = tools
    self.messages = messages

  def unread(self) -> list[dict[str, Any]]:
    """返回最后一条 assistant 回复之后尚未被模型读取的工具结果。"""
    last = max(
        (n for n, m in enumerate(self.messages) if m["role"] == "assistant"),
        default=0,
    )
    return [m for m in self.messages[last:] if m["role"] == "tool"]

  async def compact(self, force: bool = False) -> bool:
    """在不改写前缀与未读工具结果的前提下压缩对话历史。"""
    unread_ids = {id(m) for m in self.unread()}
    results = [
        (n, m) for n, m in enumerate(self.messages) if m["role"] == "tool"
    ]
    cuts: list[int] = []
    size = max(
        self.llm.estimate_prompt_tokens(self.messages),
        self.llm.prompt_tokens if force else 0,
    )
    candidates = results if force else results[: -self.cfg.keep_recent_results]
    for n, m in candidates:
      if force and self.llm.context_window and size <= self.llm.compact_at():
        break
      content = m.get("content") or ""
      if isinstance(content, str) and len(content) > 600 and id(m) not in unread_ids:
        size -= (len(content) - 400) // 4
        m["content"] = (
            content[:400]
            + "\n[... removed to save context; re-run tool if needed ...]"
        )
        cuts.append(n)
    if cuts:
      await self.session.log(f"context: trimmed {len(cuts)} old tool results")
      self.llm.prompt_tokens = self.llm.estimate_prompt_tokens(self.messages)
      if (
          not force
          or not self.llm.context_window
          or self.llm.prompt_tokens <= self.llm.compact_at()
      ):
        return True

    cut = len(self.messages) - 6
    while cut > 3 and self.messages[cut]["role"] in ("tool", "user"):
      if self.messages[cut]["role"] == "user" and not self.messages[cut].get(
          "_ple_visual"
      ):
        break
      cut -= 1
    if cut < 10:
      return bool(cuts) or self._cut_unread() if force else bool(cuts)

    try:
      notes = await self.llm.stream(
          self.messages[:cut]
          + [{"role": "user", "content": SUMMARY_COMPACT_PROMPT}],
          [],
          "none",
          self.cfg.finish_margin_sec,
          effort=self.cfg.effort_light,
      )
      await self.llm.report(notes)
    except (openai.APIError, StreamCut, CutOff, asyncio.TimeoutError) as exc:
      await self.session.log(
          f"context: summary failed ({str(exc)[:180] or 'timeout'})"
      )
      return bool(cuts) or (self._cut_unread() if force else False)

    text = visible(notes.text)
    if notes.finish is None or not text:
      return bool(cuts) or (self._cut_unread() if force else False)
    if notes.finish == "length":
      text += "\n[summary truncated at output limit]"

    self.messages = (
        self.messages[:2]
        + [{
            "role": "user",
            "content": (
                "Notes summarizing earlier turns (removed to save"
                f" context):\n{text}"
            ),
        }]
        + self.messages[cut:]
    )
    await self.session.log(f"context: compacted {cut - 2} earlier messages")
    self.llm.prompt_tokens = self.llm.estimate_prompt_tokens(self.messages)
    return True

  def _cut_unread(self) -> bool:
    """最后兜底：当首轮读入超大输出撑爆窗口时，等比例裁剪未读工具输出。"""
    unread = [
        m
        for m in self.unread()
        if isinstance(m.get("content"), str)
        and len(m["content"]) > 2 * self.cfg.unread_keep_chars
    ]
    if not unread:
      return False
    share = None
    if self.llm.context_window:
      rest = (
          self.llm.estimate_prompt_tokens(self.messages)
          - sum(len(m["content"]) for m in unread) // 4
      )
      share = (self.llm.compact_at() - rest) * 4 // len(unread)
    for m in unread:
      size = len(m["content"])
      keep = size // 2 if share is None or share >= size - 100 else share
      m["content"] = clip(m["content"], max(self.cfg.unread_keep_chars, keep))
    self.llm.prompt_tokens = self.llm.estimate_prompt_tokens(self.messages)
    return True

  async def finish(self, why: str, track_final: bool) -> str:
    """预算耗尽时用轻推理档位禁用工具请求收尾总结。"""
    self.messages.append({
        "role": "user",
        "content": (
            f"{why} Stop calling tools and immediately return your concise"
            " summary (deliverable paths and verified results)."
        ),
    })
    left = self.session.time_left()
    reserve = (
        0
        if left is None
        else left - max(5, taskbridge.time_share(left, 30) or 5)
    )
    try:
      reply = await self.llm.complete(
          self.messages,
          [],
          tool_choice="none",
          reserve=reserve,
          effort_override=self.cfg.effort_light,
          on_context_full=self.compact,
      )
      text = visible(reply.text)
    except (CutOff, openai.APIError, OutOfTime, StreamCut):
      text = ""
    if track_final and text:
      self.session.final_message = text
    return text or (self.session.final_message if track_final else "")

  async def run(
      self,
      tools_schema: list[dict[str, Any]],
      until_remaining_sec: float,
      *,
      track_final: bool = False,
      max_turns: int | None = None,
      effort: str | None = None,
  ) -> str:
    """执行主循环直到模型给出最终文本回答、达到轮数上限或触及时间保留阈值。"""
    nudges, head, turns = 0, "", 0
    while True:
      left = self.session.time_left()
      if left is not None and left < until_remaining_sec:
        return (
            await self.finish("Time budget reached for this stage.", track_final)
            if track_final
            else self._last_assistant_text()
        )
      if max_turns is not None and turns >= max_turns:
        return await self.finish(
            "Step budget reached for this stage.", track_final
        )
      turns += 1

      try:
        reply = await self.llm.complete(
            self.messages,
            tools_schema,
            tool_choice="auto",
            reserve=until_remaining_sec,
            head=head,
            effort_override=effort or self.cfg.effort_heavy,
            on_context_full=self.compact,
        )
      except OutOfTime:
        return (
            await self.finish(
                "Time budget almost exhausted and endpoint unresponsive.",
                track_final,
            )
            if track_final
            else self._last_assistant_text()
        )
      except CutOff:
        return (
            await self.finish("Stage time deadline reached.", track_final)
            if track_final
            else self._last_assistant_text()
        )

      arguments = [parse_arguments(call) for call in reply.calls.values()]
      if reply.text or reply.calls:
        self.messages.append(reply.message())
      text = visible(head + reply.text)
      if track_final and text:
        self.session.final_message = text

      if not reply.calls:
        if visible(reply.text) and reply.finish == "length":
          nudges, head = 0, head + reply.text
          self.messages.append({
              "role": "user",
              "content": (
                  f"Your reply was cut off at {self.llm.max_output} tokens."
                  " Continue concisely (write long output to files instead)."
              ),
          })
          continue
        if visible(reply.text) or nudges >= self.cfg.max_empty_nudges:
          return text or (self.session.final_message if track_final else "")
        nudges += 1
        self.messages.append({
            "role": "user",
            "content": "Continue and provide your final summary when complete.",
        })
        continue

      nudges, head = 0, ""
      for call, args in zip(reply.calls.values(), arguments):
        result = (
            await self.tools.run_tool(call["name"], args)
            if isinstance(args, dict)
            else args
        )
        if reply.finish == "length" and isinstance(args, str):
          result += (
              f" Your call hit {self.llm.max_output}-token limit; write large"
              " files in smaller chunks."
          )
        self.messages.append(
            {"role": "tool", "tool_call_id": call["id"], "content": result}
        )

      if self.tools.pending_visuals:
        visuals = list(self.tools.pending_visuals)
        self.tools.pending_visuals.clear()
        if self.llm.vision_enabled:
          for label, data_uri in visuals:
            self.messages.append(make_visual_message(label, data_uri))
        else:
          self.messages.append({
              "role": "user",
              "content": (
                  "Visual rendering completed, but current model endpoint"
                  " rejected image input. Inspect file via python3 in bash."
              ),
          })

      left = self.session.time_left()
      if self.messages[-1]["role"] == "tool":
        budget_parts: list[str] = []
        if max_turns is not None:
          budget_parts.append(f"step {turns}/{max_turns}")
        if left is not None:
          budget_parts.append(f"{int(left // 60)} min left")
        if budget_parts:
          self.messages[-1]["content"] += f"\n[{', '.join(budget_parts)}]"
        if track_final and max_turns is not None:
          rem = max_turns - turns
          if rem == self.cfg.wrap_up_warning_turns:
            self.messages[-1]["content"] += (
                f"\n[BUDGET WARNING: Only {rem} tool turns left in this stage!"
                " STOP exploratory tuning immediately. Propagate your BEST"
                " verified feasible design into ALL required deliverable files"
                " at the exact graded path(s), run check_deliverables, and"
                " conclude cleanly.]"
            )
          elif rem == self.cfg.final_flush_turns:
            self.messages[-1]["content"] += (
                f"\n[FINAL FLUSH ALERT: Only {rem} tool turns left! Immediately"
                " write/repack your final deliverable files on disk and run"
                " check_deliverables right now.]"
            )

      if self.llm.prompt_tokens > self.llm.compact_at():
        await self.compact(force=False)

  def _last_assistant_text(self) -> str:
    """提取最近一条非空 assistant 文本作为兜底返回值。"""
    for msg in reversed(self.messages):
      if msg.get("role") == "assistant" and visible(msg.get("content")):
        return visible(msg.get("content"))
    return ""


def _is_pass_verdict(verdict: str) -> bool:
  """判断独立审查员是否给出了明确无缺陷的 `PASS` 结论。"""
  return verdict.strip("*_. \r\n\t").upper() == "PASS"


def _has_time_for_step(
    session: taskbridge.Session, reserve_sec: float, min_step_sec: int
) -> bool:
  """检查在保留 `reserve_sec` 之后是否至少还够运行一轮新步骤。"""
  left = session.time_left()
  return left is None or (left - reserve_sec) >= min_step_sec


async def _cleanup_temp(session: taskbridge.Session) -> None:
  """结束前尽力清理 `/tmp/.ple_*` 临时脚本与渲染文件。"""
  left = session.time_left()
  if left is not None and left < 10:
    return
  try:
    await session.exec("rm -rf /tmp/.ple_*", timeout_sec=15)
  except (taskbridge.TaskError, taskbridge.Cancelled):
    pass


async def solve_task(
    session: taskbridge.Session,
    *,
    cfg: HarnessConfig | None = None,
    llm_factory: Callable[[taskbridge.Session, HarnessConfig], LLMClient] | None = None,
) -> str:
  """执行完整的 PLE 任务求解闭环并返回最终交付总结。"""
  cfg = cfg or load_config()
  tools = ToolRegistry(session, cfg)
  llm = llm_factory(session, cfg) if llm_factory else LLMClient(session, cfg)

  mcp_note = await tools.connect_mcp()
  snapshot = await tools.collect_env_snapshot()
  initial_prompt = (
      f"{session.instruction}\n\n{snapshot}"
      if snapshot
      else session.instruction
  )

  total = session.time_left()
  minutes = int(total / 60) if total is not None else "unlimited"
  is_fast = (
      total is not None
      and total < cfg.fast_task_threshold_sec
      and not cfg.force_multi_stage
  )

  if is_fast:
    finish_margin = min(cfg.finish_margin_sec, max(total, 0.0) / 4.0)
    worker_msgs = [
        {
            "role": "system",
            "content": FAST_WORKER_SYSTEM.format(
                workdir=session.workdir, mcp=mcp_note, minutes=minutes
            ),
        },
        {"role": "user", "content": initial_prompt},
    ]
    worker = ConversationRunner(session, cfg, llm, tools, worker_msgs)
    summary = await worker.run(
        tools.full_tools(),
        finish_margin,
        track_final=True,
        max_turns=cfg.max_worker_turns,
        effort=cfg.effort_heavy,
    )
    await _cleanup_temp(session)
    return summary or session.final_message

  verify_reserve = (
      float(cfg.finish_margin_sec)
      if total is None
      else max(float(cfg.finish_margin_sec), total * cfg.verify_share)
  )
  worker_msgs = [
      {
          "role": "system",
          "content": WORKER_SYSTEM.format(
              workdir=session.workdir, mcp=mcp_note, minutes=minutes
          ),
      },
      {"role": "user", "content": initial_prompt},
  ]
  worker = ConversationRunner(session, cfg, llm, tools, worker_msgs)
  summary = await worker.run(
      tools.full_tools(),
      verify_reserve,
      track_final=True,
      max_turns=cfg.max_worker_turns,
      effort=cfg.effort_heavy,
  )

  # 零 LLM Token 确定性前置门控：发现缺文件/坏 Zip/Excel 公式错时直接打回修复
  audit = await tools.audit_deliverables()
  if audit["errors"] and _has_time_for_step(
      session, cfg.finish_margin_sec, cfg.min_step_sec
  ):
    await session.log(
        f"deterministic gate caught {len(audit['errors'])} error(s); routing"
        " directly back to worker"
    )
    worker.messages.append({
        "role": "user",
        "content": (
            "Automated pre-verification found deterministic issues in your"
            f" deliverables:\n{audit['report']}\n\nFix these exact issues,"
            " re-check with check_deliverables, and reply with your updated"
            " summary."
        ),
    })
    next_reserve = min(
        verify_reserve,
        float(cfg.finish_margin_sec + cfg.min_step_sec),
    )
    summary = (
        await worker.run(
            tools.full_tools(),
            next_reserve,
            track_final=True,
            max_turns=cfg.max_fix_turns,
            effort=cfg.effort_heavy,
        )
        or summary
    )
    audit = await tools.audit_deliverables()

  # 全新上下文独立总工审查 + 最多 max_fix_rounds 轮定向修复
  for round_idx in range(cfg.max_fix_rounds):
    if not _has_time_for_step(
        session, cfg.finish_margin_sec, cfg.min_step_sec
    ):
      break
    verifier_prompt = (
        f"## Task\n{session.instruction}\n\n"
        f"## Environment Snapshot\n{snapshot or '(unavailable)'}\n\n"
        f"## Deterministic Pre-Check\n{audit['report']}\n\n"
        f"## Engineer Summary\n{summary or session.final_message}"
    )
    verifier_msgs = [
        {
            "role": "system",
            "content": VERIFIER_SYSTEM.format(
                workdir=session.workdir,
                mcp=mcp_note,
                max_turns=cfg.max_verify_turns,
            ),
        },
        {"role": "user", "content": verifier_prompt},
    ]
    verifier_runner = ConversationRunner(
        session, cfg, llm, tools, verifier_msgs
    )
    verdict = await verifier_runner.run(
        tools.readonly_tools(),
        float(cfg.finish_margin_sec + cfg.min_step_sec),
        track_final=False,
        max_turns=cfg.max_verify_turns,
        effort=cfg.effort_heavy,
    )
    await session.log(
        f"verifier round {round_idx + 1}: {(verdict or '(empty)')[:500]}"
    )
    if not verdict or _is_pass_verdict(verdict):
      break
    if not _has_time_for_step(
        session, cfg.finish_margin_sec, cfg.min_step_sec
    ):
      break

    worker.messages.append({
        "role": "user",
        "content": (
            "Independent Principal Engineer review found these"
            f" defects:\n{verdict}\n\nFix every item above, run"
            " check_deliverables, and reply with your updated final summary."
        ),
    })
    summary = (
        await worker.run(
            tools.full_tools(),
            float(cfg.finish_margin_sec),
            track_final=True,
            max_turns=cfg.max_fix_turns,
            effort=cfg.effort_heavy,
        )
        or summary
    )
    audit = await tools.audit_deliverables()

  if audit["errors"] and _has_time_for_step(
      session, cfg.finish_margin_sec, cfg.min_step_sec
  ):
    await session.log(
        f"final deterministic flush caught {len(audit['errors'])} error(s);"
        " running quick repair"
    )
    worker.messages.append({
        "role": "user",
        "content": (
            "Final automated deliverable audit still found deterministic"
            f" errors:\n{audit['report']}\n\nFix these exact deterministic"
            " issues, run check_deliverables, and reply with your updated final"
            " summary."
        ),
    })
    summary = (
        await worker.run(
            tools.full_tools(),
            float(cfg.finish_margin_sec),
            track_final=True,
            max_turns=min(15, cfg.max_fix_turns),
            effort=cfg.effort_heavy,
        )
        or summary
    )

  await _cleanup_temp(session)
  return summary or session.final_message
