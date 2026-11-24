# ple-eor-harness

面向 Google Physical-Engineering's Last Exam (PLE) 的高性价比、防硬约束悬崖 Agent Harness。

## 核心设计

- **零 LLM Token 启动勘察**：首轮前自动扫描容器目录、工程库与基线文件时间戳，免去冗长探索回合。
- **确定性前置门控**：在调度独立审查员前，零成本检查文件存在性、`.zip` 结构、`.xlsx` 公式报错（`#REF!` 等）及未缓存公式值、`.docx`/`.pdf`/`.ifc` 完整性。
- **工程图纸按需视觉切片 (`inspect_visual`)**：支持 `.pdf`/`.docx`/`.xlsx`/`.pptx`/图片渲染与归一化裁剪放大，并自动淘汰旧图防止爆上下文。
- **独立总工复核闭环**：在全新上下文中读取磁盘真实交付物重算硬约束，降低 $G=0$（0.4 分封顶）风险。

## 参数调节位置

- [config.py](config.py) 顶部集中配置：`ECONOMY_MODE`（`1` 省额度 / `0` 全配冲榜）、`COMPACT_AT_TOKENS`、`KEEP_RECENT_IMAGES`、`VERIFY_SHARE`、`MAX_VERIFY_TURNS`、`MAX_FIX_ROUNDS`。
- [submission.yaml](submission.yaml)：`model_api` 与 `env:` 覆盖项。
