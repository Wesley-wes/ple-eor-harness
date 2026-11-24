"""ple-eor-harness WebSocket 服务主入口。"""

from __future__ import annotations

import sys

from config import load_config
from orchestrator import solve_task
import taskbridge


async def solve(session: taskbridge.Session) -> str:
  """供 `taskbridge.run` 调度的单任务异步入口函数。"""
  cfg = load_config()
  print(
      f"ple-eor-harness: workdir={session.workdir} model={cfg.model_name}"
      f" economy={int(cfg.economy_mode)} mcp={len(session.mcp_servers)}",
      file=sys.stderr,
      flush=True,
  )
  return await solve_task(session, cfg=cfg)


if __name__ == "__main__":
  taskbridge.run(solve)
