"""ple-eor-harness 离线单元测试（零外部 API 消耗）。"""

from __future__ import annotations

import asyncio
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import types
import zipfile

from PIL import Image
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
  sys.path.insert(0, str(ROOT))

import config
import llm_client
import orchestrator
import tools


class FakeDelta(types.SimpleNamespace):
  """模拟 OpenAI 流式 chunk 的 delta/tool_call 对象。"""


class FakeSession:
  """离线单测用模拟 taskbridge.Session，记录调用与返回可控容器响应。"""

  def __init__(self, time_left_sec: float | None = 21600.0):
    self.instruction = "Design a code-compliant beam and deliver /app/out/report.md."
    self.workdir = "/app"
    self.limits = {"exec_timeout_sec": 600}
    self.mcp_servers: list[dict] = []
    self.final_message = ""
    self._left = time_left_sec
    self.logs: list[str] = []
    self.usages: list[tuple] = []
    self.files: dict[str, bytes] = {}
    self.exec_calls: list[str] = []
    self.audit_mode = "ok"  # 可设置为 "fail_once_then_ok" 或 "ok"

  def time_left(self) -> float | None:
    return self._left

  async def log(self, text: str) -> None:
    self.logs.append(text)

  async def usage(self, model: str, inp: int, out: int, cached: int) -> None:
    self.usages.append((model, inp, out, cached))

  async def read_file(self, path: str) -> bytes:
    return self.files[path]

  async def write_file(self, path: str, data: bytes | str, append: bool = False) -> int:
    raw = data.encode() if isinstance(data, str) else bytes(data)
    if append and path in self.files:
      self.files[path] += raw
    else:
      self.files[path] = raw
    return len(self.files[path])

  async def exec(self, command: str, timeout_sec: int = 120) -> dict:
    self.exec_calls.append(command)
    if "skip_dirs" in command and "available_cli" not in command and "baseline" not in command and "pkgs" in command:
      return {
          "exit_code": 0,
          "output": json.dumps({
              "roots": ["/app"],
              "files": {"/app/input.txt": {"size": 12, "mtime_ns": 1}},
              "cmds": {"python3": True, "pdftoppm": True},
              "pkgs": {"numpy": True, "openpyxl": True},
          }),
      }
    if "baseline =" in command:
      return {"exit_code": 0, "output": json.dumps(list(self.files.keys()))}
    if "ERR_TOKENS" in command:
      if self.audit_mode == "fail_once_then_ok":
        self.audit_mode = "ok"
        return {
            "exit_code": 0,
            "output": json.dumps({
                "errors": ["/app/out/report.md: empty (0 bytes)"],
                "warnings": [],
                "notes": [],
            }),
        }
      return {
          "exit_code": 0,
          "output": json.dumps({
              "errors": [],
              "warnings": [],
              "notes": ["/app/out/report.md: regular file (128 bytes)"],
          }),
      }
    return {"exit_code": 0, "output": "ok"}


def test_config_presets_and_model_detection(monkeypatch: pytest.MonkeyPatch) -> None:
  """验证 ECONOMY_MODE 与 FULL 预设切换及模型特性识别。"""
  monkeypatch.setenv("MODEL_NAME", "gemini-3.8-flash")
  monkeypatch.setenv("ECONOMY_MODE", "1")
  cfg_eco = config.load_config()
  assert cfg_eco.economy_mode is True
  assert cfg_eco.effort_heavy == "high"
  assert cfg_eco.effort_light == "low"
  assert cfg_eco.cache_mark is False
  assert cfg_eco.max_verify_turns == 6
  assert cfg_eco.max_fix_rounds == 1

  monkeypatch.setenv("MODEL_NAME", "claude-opus-5-5")
  monkeypatch.setenv("ECONOMY_MODE", "0")
  cfg_full = config.load_config()
  assert cfg_full.economy_mode is False
  assert cfg_full.effort_heavy == "max"
  assert cfg_full.cache_mark is True
  assert cfg_full.max_verify_turns == 15
  assert cfg_full.max_fix_rounds == 2


def test_sanitize_and_mark_strips_internal_keys_and_marks_claude() -> None:
  """验证发送前剥离 _ple_* 键，并对 Claude 的文本与多模态消息打缓存断点。"""
  vis = llm_client.make_visual_message("sheet-1", "data:image/png;base64,AAAA")
  msgs = [
      {"role": "system", "content": "sys"},
      {"role": "user", "content": "task"},
      vis,
  ]
  sent = llm_client.sanitize_and_mark(msgs, cache_mark=True)
  assert all(not k.startswith("_") for m in sent for k in m)
  assert sent[0]["content"][0]["cache_control"] == {"type": "ephemeral"}
  assert sent[-1]["content"][-1]["cache_control"] == {"type": "ephemeral"}
  # 原始消息不得被污染
  assert "_ple_visual" in msgs[2]


def test_prune_old_images_and_token_estimate() -> None:
  """验证超限旧图被替换为文本占位符，且图片按固定配额估算 Token。"""
  huge_b64 = "A" * 400_000
  msgs = [
      {"role": "system", "content": "sys"},
      llm_client.make_visual_message("p1", f"data:image/png;base64,{huge_b64}"),
      llm_client.make_visual_message("p2", f"data:image/png;base64,{huge_b64}"),
      llm_client.make_visual_message("p3", f"data:image/png;base64,{huge_b64}"),
  ]
  # 图片不能按 400k // 4 = 100k token 估算，而应接近 3 * 1600
  est = llm_client.estimate_messages_tokens(msgs, image_token_estimate=1600)
  assert est < 6_000

  pruned = llm_client.prune_old_images(msgs, keep_recent=2)
  assert pruned == 1
  assert isinstance(msgs[1]["content"], str)
  assert "omitted" in msgs[1]["content"]
  assert isinstance(msgs[2]["content"], list)
  assert isinstance(msgs[3]["content"], list)


def test_reply_stream_preserves_gemini_signature_and_filters_unsigned_thinking() -> None:
  """验证流式 delta 合并正确保留 Gemini 思维签名并过滤未签名 Claude 思考块。"""
  rep = llm_client.Reply()
  rep.extra = {
      "thinking_blocks": [
          {"type": "thinking", "thinking": "signed", "signature": "sig_ok"},
          {"type": "thinking", "thinking": "incomplete"},
      ]
  }
  part = FakeDelta(
      index=0,
      id="call_1",
      function=FakeDelta(name="bash", arguments='{"command":"ls"}'),
      model_extra={"extra_content": {"google": {"thought_signature": "ts123"}}},
  )
  rep.add_call(part)
  msg = rep.message()
  assert msg["tool_calls"][0]["extra_content"]["google"]["thought_signature"] == "ts123"
  assert len(msg["thinking_blocks"]) == 1
  assert msg["thinking_blocks"][0]["signature"] == "sig_ok"


def test_prepare_image_crop_and_resize() -> None:
  """验证工程图纸归一化裁剪与长边缩放输出合法 PNG data URI。"""
  img = Image.new("RGB", (2000, 1000), color=(20, 40, 60))
  buf = BytesIO()
  img.save(buf, format="PNG")
  uri, w, h = tools.prepare_image_data_uri(
      buf.getvalue(), crop=[0.0, 0.0, 0.5, 0.5], max_side=600
  )
  assert uri.startswith("data:image/png;base64,")
  assert w == 600 and h == 300


def _make_xlsx(path: Path, *, error_cell: bool = False, uncached: bool = False) -> None:
  """构造测试用最小合法或含缺陷的 .xlsx 文件。"""
  cell_xml = '<c r="A1"><v>42</v></c>'
  if error_cell:
    cell_xml = '<c r="A1" t="e"><f>1/0</f><v>#DIV/0!</v></c>'
  elif uncached:
    cell_xml = '<c r="A1"><f>2+2</f></c>'
  sheet_xml = (
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
      f"<sheetData><row r=\"1\">{cell_xml}</row></sheetData></worksheet>"
  )
  with zipfile.ZipFile(path, "w") as zf:
    zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)


def _make_docx(path: Path, text: str) -> None:
  """构造测试用最小 .docx 文件。"""
  doc_xml = (
      '<?xml version="1.0" encoding="UTF-8"?>'
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
      f"<w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>"
  )
  with zipfile.ZipFile(path, "w") as zf:
    zf.writestr("word/document.xml", doc_xml)


def test_deliverable_audit_script_detects_xlsx_docx_zip_issues(tmp_path: Path) -> None:
  """验证确定性审计脚本能检出 Excel 报错/未缓存公式、空 Word 及 Zip 内嵌损坏文件。"""
  ok_xlsx = tmp_path / "ok.xlsx"
  err_xlsx = tmp_path / "err.xlsx"
  uncached_xlsx = tmp_path / "uncached.xlsx"
  empty_docx = tmp_path / "empty.docx"
  pkg_zip = tmp_path / "submission.zip"

  _make_xlsx(ok_xlsx)
  _make_xlsx(err_xlsx, error_cell=True)
  _make_xlsx(uncached_xlsx, uncached=True)
  _make_docx(empty_docx, "")
  with zipfile.ZipFile(pkg_zip, "w") as zf:
    zf.write(err_xlsx, arcname="nested/calc.xlsx")

  targets = [str(ok_xlsx), str(err_xlsx), str(uncached_xlsx), str(empty_docx), str(pkg_zip)]
  proc = subprocess.run(
      [sys.executable, "-c", tools.DELIVERABLE_AUDIT_SCRIPT, json.dumps(targets)],
      capture_output=True, text=True, check=True,
  )
  res = json.loads(proc.stdout.strip())
  errs = "\n".join(res["errors"])
  warns = "\n".join(res["warnings"])
  assert "err.xlsx" in errs and "#DIV/0!" in errs
  assert "submission.zip!nested/calc.xlsx" in errs
  assert "empty.docx" in errs
  assert "uncached.xlsx" in warns and "lack cached <v>" in warns


def test_solve_task_fast_path_and_multistage_gate(monkeypatch: pytest.MonkeyPatch) -> None:
  """端到端模拟：验证短任务快速直通与长任务（确定性门控 + 独立复核修复）流程。"""
  monkeypatch.setenv("MODEL_NAME", "gemini-3.8-flash")
  monkeypatch.setenv("ECONOMY_MODE", "1")
  cfg = config.load_config()

  class ScriptedLLM(llm_client.LLMClient):
    def __init__(self, session, cfg, scripted):
      super().__init__(session, cfg, client=object())
      self.scripted = list(scripted)
      self.calls_seen: list[dict] = []

    async def complete(self, messages, tools_schema, **kwargs):
      self.calls_seen.append({
          "sys": messages[0]["content"][:30],
          "user0": messages[1]["content"],
          "effort": kwargs.get("effort_override"),
      })
      return self.scripted.pop(0)

  def _reply(text="", calls=None):
    r = llm_client.Reply()
    r.text = text
    r.finish = "tool_calls" if calls else "stop"
    if calls:
      for i, c in enumerate(calls):
        r.calls[i] = {
            "id": f"c_{i}", "name": c[0], "arguments": json.dumps(c[1]),
            "extra": {}, "function_extra": {},
        }
    return r

  # 1. 短任务 (<900s) 走单阶段快速路径，不调用独立 Verifier
  fast_session = FakeSession(time_left_sec=120.0)
  fast_llm = ScriptedLLM(fast_session, cfg, [
      _reply(calls=[("write_file", {"path": "/app/hello.txt", "content": "hi"})]),
      _reply(text="Done /app/hello.txt"),
  ])
  out_fast = asyncio.run(
      orchestrator.solve_task(fast_session, cfg=cfg, llm_factory=lambda s, c: fast_llm)
  )
  assert out_fast == "Done /app/hello.txt"
  assert len(fast_llm.calls_seen) == 2

  # 2. 长任务 (6h) 验证：
  #    Worker 写占位 -> 确定性门控拦截 0 字节文件并零 Verifier 消耗打回 -> Worker 修复
  #    -> 独立 Verifier 发现缺陷 -> Worker 修复 -> 独立 Verifier? (max_fix_rounds=1 停止)
  long_session = FakeSession(time_left_sec=21600.0)
  long_session.audit_mode = "fail_once_then_ok"
  scripted_long = [
      # Worker 第 1 轮完成
      _reply(calls=[("write_file", {"path": "/app/out/report.md", "content": ""})]),
      _reply(text="Initial draft ready"),
      # 确定性门控拦截后直接打回 Worker 修复（不消耗 Verifier）
      _reply(calls=[("write_file", {"path": "/app/out/report.md", "content": "OK report"})]),
      _reply(text="Fixed empty report"),
      # 独立 Verifier 审查并提出 1 条缺陷
      _reply(text="1. Missing shear safety factor check in /app/out/report.md"),
      # Worker 定向修复缺陷
      _reply(text="Updated /app/out/report.md with shear safety factor check = 2.1"),
  ]
  long_llm = ScriptedLLM(long_session, cfg, scripted_long)
  out_long = asyncio.run(
      orchestrator.solve_task(long_session, cfg=cfg, llm_factory=lambda s, c: long_llm)
  )
  assert "shear safety factor" in out_long
  assert "<environment_snapshot>" in long_llm.calls_seen[0]["user0"]
  assert any("deterministic gate" in log for log in long_session.logs)
  assert len(long_llm.calls_seen) == 6
