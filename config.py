"""集中管理 ple-eor-harness 的全部可调超参数与预设配置。

所有可调开关与阈值均置于本文件顶部，可通过 `submission.yaml` 的 `env:`
或运行环境变量直接覆盖，无需改动业务代码。
"""

from __future__ import annotations

import dataclasses
import os
import re

# =====================================================================
# 1. 模式与模型推理参数（在此集中调参）
# =====================================================================
DEFAULT_ECONOMY_MODE = True  # "1" 开启省额度/免费层模式，"0" 开启全配冲榜模式
DEFAULT_ECONOMY_EFFORT_HEAVY = "high"  # v4: 主求解保持 high 推理深度，避免省思考损伤 G=1 可行性与约束召回
DEFAULT_MAX_OUTPUT_TOKENS = 32_768
DEFAULT_MIN_OUTPUT_TOKENS = 1_024
DEFAULT_REASONING_LIGHT = "low"  # 摘要压缩 / 超时收尾等轻任务推理强度
MAX_EFFORT_MODELS = ("claude", "glm", "gpt-6", "deepseek-v4")
RESPONSES_MODELS = ("gpt-6",)

# =====================================================================
# 2. 阶段预算与调度参数（在此集中调参）
# =====================================================================
DEFAULT_FAST_TASK_THRESHOLD_SEC = 900  # 短于 15 分钟的任务（如 kit check）走单阶段快速通道
DEFAULT_VERIFY_SHARE = 0.20  # 预留 20% 任务时长给确定性门控 + 独立总工复核
DEFAULT_FINISH_MARGIN_SEC = 180  # 最后 3 分钟强制收尾交付，避免硬超时丢总结
DEFAULT_WRAP_UP_SEC = 180  # 收尾总结调用的最大等待秒数
DEFAULT_MIN_STEP_SEC = 120  # 开启下一轮复核/修复至少需要的剩余秒数
DEFAULT_MAX_EMPTY_NUDGES = 2  # 连续空回复最多追问次数
DEFAULT_MAX_WORKER_TURNS = 120  # v3: 主求解单轮上限（留足余量并在结束前 10/3 轮强制提醒落盘）
DEFAULT_MAX_FIX_TURNS = 50  # v3: 前置门控/总工复核后的定向修复轮次上限
DEFAULT_WRAP_UP_WARNING_TURNS = 10  # v3: 距上限 10 轮停止探索，转入最优方案写盘
DEFAULT_FINAL_FLUSH_TURNS = 3  # v3: 距上限 3 轮触发紧急落盘与 check_deliverables 校验

# 省额度/高缓存模式与全配冲榜模式差异化预设（v3 防频繁摘要破坏前缀缓存；v2 原值见注释）
ECONOMY_PRESET = {
    "compact_at_tokens": 120_000,   # v3: 提高至 120k，避免百轮求解中途反复摘要打断 90%+ 前缀缓存（v2: 64_000）
    "tool_result_chars": 16_000,    # v4: 放宽单次工具输出裁剪阈值（v3: 14_000）
    "keep_recent_results": 8,       # v3: 保留最近 8 条工具输出（v2: 6）
    "keep_recent_images": 2,
    "default_pdf_dpi": 150,
    "max_image_side_px": 1280,
    "max_verify_turns": 18,         # v4.2: 给足独立总工运行整合验证脚本、IFC/CAD 核查与跨文件数值对账的轮次（v4: 12）
    "max_fix_rounds": 2,            # v4: PASS 时立即退出；允许首轮修复后再复验防回归（v3: 1）
}

FULL_PRESET = {
    "compact_at_tokens": 180_000,
    "tool_result_chars": 30_000,
    "keep_recent_results": 12,
    "keep_recent_images": 3,
    "default_pdf_dpi": 200,
    "max_image_side_px": 2048,
    "max_verify_turns": 15,
    "max_fix_rounds": 2,
}

# =====================================================================
# 3. 上下文压缩、图像与 MCP 限制
# =====================================================================
DEFAULT_CONTEXT_MARGIN_TOKENS = 1_024
DEFAULT_UNREAD_KEEP_CHARS = 600
DEFAULT_IMAGE_TOKEN_ESTIMATE = 1_600  # 单张图片固定折算 Token，防止 Base64 字符数误触发压缩
DEFAULT_MAX_PDF_DPI = 350
DEFAULT_MAX_IMAGE_BYTES = 4 * 1024 * 1024
DEFAULT_DIRECT_MCP_CHARS = 40_000
DEFAULT_MAX_TOOLS = 128
DEFAULT_REQUEST_TIMEOUT_SEC = 900
# v2: 延长 429/503 退避序列至 ~16 分钟总窗口（v1: (5, 15, 30, 60, 120)），受剩余任务时间保护不卡死短任务
DEFAULT_RETRY_WAITS = (8, 15, 30, 45, 60, 90, 120, 120, 120, 120, 120, 120)
DEFAULT_TMP_GLOB = "/tmp/.ple_*"

# OpenAI/Claude/Gemini/vLLM 常见错误正则
RESPONSES_ONLY_RE = re.compile(
    r"/v1/responses|not supported.{0,80} in /v1/chat/completions"
)
CONTEXT_FULL_RE = re.compile(
    r"context.?(length|window|size|limit)|maximum context|too many"
    r" tokens|prompt is too long|maximum prompt length"
    r"|(input|prompt|request|messages?)\b[^.]{0,40}(too long|exceed)"
    r"|exceed[^.]{0,40}(token|context)",
    re.I,
)
WINDOW_RE = re.compile(
    r"maximum context length (?:is |of )?(\d+)"
    r"|context (?:window|length|size)(?: limit)?(?: is| of)? (\d+)"
    r"|tokens? > (\d+) maximum|maximum number of tokens allowed \((\d+)\)"
    r"|maximum prompt length is (\d+)",
    re.I,
)
PROMPT_RE = re.compile(
    r"(\d+) input tokens|(\d+) in the messages|prompt is too long: (\d+)"
    r"|input token count \((\d+)\)|request contains (\d+) tokens",
    re.I,
)
UNSUPPORTED_RE = re.compile(
    r"unsupported|unrecogni[sz]ed|unknown|not supported|does not support|not"
    r" (allowed|permitted)"
    r"|extra (inputs|fields)|unexpected",
    re.I,
)
IMAGE_UNSUPPORTED_RE = re.compile(
    r"image_url|vision|multimodal|does not support images|cannot read image"
    r"|invalid.*image",
    re.I,
)


def _env_bool(name: str, default: bool) -> bool:
  """读取布尔型环境变量（支持 1/true/yes/on）。"""
  raw = os.environ.get(name)
  if raw is None or not raw.strip():
    return default
  return raw.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
  """读取整型环境变量，非法值时安全回退到默认值。"""
  raw = os.environ.get(name)
  if raw is None or not raw.strip():
    return default
  try:
    return int(raw.strip())
  except ValueError:
    return default


def _env_float(name: str, default: float) -> float:
  """读取浮点型环境变量，非法值时安全回退到默认值。"""
  raw = os.environ.get(name)
  if raw is None or not raw.strip():
    return default
  try:
    return float(raw.strip())
  except ValueError:
    return default


@dataclasses.dataclass(frozen=True)
class HarnessConfig:
  """不可变运行时配置快照，便于单测隔离与参数注入。"""

  model_name: str
  base_url: str | None
  api_key: str
  economy_mode: bool
  effort_heavy: str
  effort_light: str
  cache_mark: bool
  use_responses_api: bool
  max_output_tokens: int
  min_output_tokens: int
  fast_task_threshold_sec: int
  force_multi_stage: bool
  verify_share: float
  finish_margin_sec: int
  wrap_up_sec: int
  min_step_sec: int
  max_empty_nudges: int
  max_worker_turns: int
  max_fix_turns: int
  wrap_up_warning_turns: int
  final_flush_turns: int
  compact_at_tokens: int
  context_margin_tokens: int
  tool_result_chars: int
  unread_keep_chars: int
  keep_recent_results: int
  keep_recent_images: int
  image_token_estimate: int
  default_pdf_dpi: int
  max_pdf_dpi: int
  max_image_side_px: int
  max_image_bytes: int
  max_verify_turns: int
  max_fix_rounds: int
  direct_mcp_chars: int
  max_tools: int
  request_timeout_sec: int
  retry_waits: tuple[int, ...]


def load_config() -> HarnessConfig:
  """从当前环境变量加载一套完整的 Harness 配置。

  Returns:
    构建好的 `HarnessConfig` 配置实例。
  """
  model_name = os.environ.get("MODEL_NAME", "")
  economy_mode = _env_bool("ECONOMY_MODE", DEFAULT_ECONOMY_MODE)
  preset = ECONOMY_PRESET if economy_mode else FULL_PRESET
  if economy_mode:
    default_heavy = DEFAULT_ECONOMY_EFFORT_HEAVY
  elif any(m in model_name.lower() for m in MAX_EFFORT_MODELS):
    default_heavy = "max"
  else:
    default_heavy = "high"
  effort_heavy = os.environ.get("REASONING_EFFORT") or default_heavy
  effort_light = os.environ.get("REASONING_EFFORT_LIGHT") or (
      DEFAULT_REASONING_LIGHT
  )

  return HarnessConfig(
      model_name=model_name,
      base_url=os.environ.get("MODEL_BASE_URL") or os.environ.get(
          "OPENAI_BASE_URL"
      ),
      api_key=(
          os.environ.get("MODEL_API_KEY")
          or os.environ.get("OPENAI_API_KEY")
          or "none"
      ),
      economy_mode=economy_mode,
      effort_heavy=effort_heavy,
      effort_light=effort_light,
      cache_mark="claude" in model_name.lower(),
      use_responses_api=model_name.lower().startswith(RESPONSES_MODELS),
      max_output_tokens=_env_int("MAX_OUTPUT_TOKENS", DEFAULT_MAX_OUTPUT_TOKENS),
      min_output_tokens=DEFAULT_MIN_OUTPUT_TOKENS,
      fast_task_threshold_sec=_env_int(
          "FAST_TASK_THRESHOLD_SEC", DEFAULT_FAST_TASK_THRESHOLD_SEC
      ),
      force_multi_stage=_env_bool("FORCE_MULTI_STAGE", False),
      verify_share=_env_float("VERIFY_SHARE", DEFAULT_VERIFY_SHARE),
      finish_margin_sec=_env_int("FINISH_MARGIN_SEC", DEFAULT_FINISH_MARGIN_SEC),
      wrap_up_sec=_env_int("WRAP_UP_SEC", DEFAULT_WRAP_UP_SEC),
      min_step_sec=_env_int("MIN_STEP_SEC", DEFAULT_MIN_STEP_SEC),
      max_empty_nudges=DEFAULT_MAX_EMPTY_NUDGES,
      max_worker_turns=_env_int("MAX_WORKER_TURNS", DEFAULT_MAX_WORKER_TURNS),
      max_fix_turns=_env_int("MAX_FIX_TURNS", DEFAULT_MAX_FIX_TURNS),
      wrap_up_warning_turns=_env_int(
          "WRAP_UP_WARNING_TURNS", DEFAULT_WRAP_UP_WARNING_TURNS
      ),
      final_flush_turns=_env_int(
          "FINAL_FLUSH_TURNS", DEFAULT_FINAL_FLUSH_TURNS
      ),
      compact_at_tokens=_env_int(
          "COMPACT_AT_TOKENS", preset["compact_at_tokens"]
      ),
      context_margin_tokens=DEFAULT_CONTEXT_MARGIN_TOKENS,
      tool_result_chars=_env_int(
          "TOOL_RESULT_CHARS", preset["tool_result_chars"]
      ),
      unread_keep_chars=DEFAULT_UNREAD_KEEP_CHARS,
      keep_recent_results=_env_int(
          "KEEP_RECENT_RESULTS", preset["keep_recent_results"]
      ),
      keep_recent_images=_env_int(
          "KEEP_RECENT_IMAGES", preset["keep_recent_images"]
      ),
      image_token_estimate=DEFAULT_IMAGE_TOKEN_ESTIMATE,
      default_pdf_dpi=_env_int("DEFAULT_PDF_DPI", preset["default_pdf_dpi"]),
      max_pdf_dpi=DEFAULT_MAX_PDF_DPI,
      max_image_side_px=_env_int(
          "MAX_IMAGE_SIDE_PX", preset["max_image_side_px"]
      ),
      max_image_bytes=DEFAULT_MAX_IMAGE_BYTES,
      max_verify_turns=_env_int("MAX_VERIFY_TURNS", preset["max_verify_turns"]),
      max_fix_rounds=_env_int("MAX_FIX_ROUNDS", preset["max_fix_rounds"]),
      direct_mcp_chars=DEFAULT_DIRECT_MCP_CHARS,
      max_tools=DEFAULT_MAX_TOOLS,
      request_timeout_sec=DEFAULT_REQUEST_TIMEOUT_SEC,
      retry_waits=DEFAULT_RETRY_WAITS,
  )
