# ple-eor-harness

面向 Google Physical-Engineering's Last Exam (PLE) 的高性价比、防硬约束悬崖 Agent Harness（Apache-2.0 开源）。

## 核心设计

- **零 LLM Token 启动勘察**：首轮前自动扫描容器目录、工程库与基线文件时间戳，免去冗长探索回合。
- **确定性前置门控**：在调度独立审查员前，零成本检查文件存在性、`.zip` 结构、`.xlsx` 公式报错（`#REF!` 等）及未缓存公式值、`.docx`/`.pdf`/`.ifc` 完整性。
- **工程图纸按需视觉切片 (`inspect_visual`)**：支持 `.pdf`/`.docx`/`.xlsx`/`.pptx`/图片渲染与归一化裁剪放大，并自动淘汰旧图防止爆上下文。
- **独立总工复核闭环**：在全新上下文中读取磁盘真实交付物重算硬约束，降低 $G=0$（0.4 分封顶）风险。

## 参数调节位置

- [config.py](config.py) 顶部集中配置：`ECONOMY_MODE`（`1` 省额度 / `0` 全配冲榜）、`DEFAULT_ECONOMY_EFFORT_HEAVY`、`COMPACT_AT_TOKENS`、`KEEP_RECENT_IMAGES`、`VERIFY_SHARE`、`MAX_VERIFY_TURNS`、`MAX_FIX_ROUNDS`。
- [submission.yaml](submission.yaml)：`model_api`（Stage 2 线上评测使用的 `google-cloud/<id>`）与 `env:` 覆盖项。

## 本地开发与 Kaggle 两阶段提交说明

- **本地运行与导出 Stage 1 `artifacts/`（无需 GCP 账单）**：
  在竞赛仓外部配置 `ple/local.env`（填入 `HF_TOKEN` 与 `DEEPSEEK_API_KEY` 等个人 Key），通过统一脚本运行：
  - `bash /mnt/d/wesley/kaggle_physics/run_ple.sh check`：容器化协议、构建与 MCP 冒烟体检；
  - `bash /mnt/d/wesley/kaggle_physics/run_ple.sh dev [task1,task2]`：试跑指定 Dev 题（加 `--no-export`，不改写 `artifacts/`）；
  - `bash /mnt/d/wesley/kaggle_physics/run_ple.sh full [task1,task2]`：跑满 29 道公开 Dev 题（或按题集增量补跑）并将未打包产物写入 `artifacts/`。
- **Stage 1 / Stage 2 提交清单（2027-01-05 23:59 UTC 截止）**：
  1. 本仓库根目录保留 [LICENSE](LICENSE)（Apache-2.0）、`submission.yaml`（声明官方 `google-cloud/<id>`，供 Stage 2 Google 免费提供算力）、源码与未打包的 `artifacts/`（总仓库 ≤ 1 GiB、无 Git LFS/软链接/Key）。
  2. 将代码与 `artifacts/` 打进同一个 Git Commit，运行 `uv run python -m kit check ../ple-eor-harness` 确认返回 `ready to submit`。
  3. 推至 GitHub 并在 Kaggle 提交不超过 2,000 词的 Writeup（附架构图、分数-成本图、29 题失败拆解图及 40 位 Commit SHA），**在 Writeup 中如实写明本地开发与生成 `artifacts/` 所用模型及裁判配置**。
