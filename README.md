# ple-eor-harness

Open-source (**Apache-2.0**), cost-efficient agent harness engineered against the **hard-constraint cliff** ($s = 0.4p + 0.6 G O'$) in Google's **Physical-Engineering's Last Exam (PLE)**.

- **Target Stage 2 Model (`submission.yaml`):** `google-cloud/gemini-3.8-flash`
- **Public Dev Score (`v4.4`, 29/29 usable):** **`0.3887` mean** (`11.2723` total, **`2.82x` above the `0.138` cutoff**), `27/29 > 0`, **`12/12` MCP-world passes** (`0.4371` mean), and **`93.89%` prefix-cache hit rate** (`~2.00 CNY` / `~USD 0.28` per task off-peak).

## Architecture Overview

1. **Zero-Token Container Recon (`tools.collect_env_snapshot`, `connect_mcp`):** Inventories up to `240` workspace files (sizes, modification timestamps) and installed solvers (`ifcopenshell`, `ezdxf`, `soffice`, `gmsh`, `ccx`, `ngspice`) before turn 1, keeping the initial prefix immutable for `>=93%` KV caching.
2. **Single-Source-of-Truth Solver (`WORKER_SYSTEM`):** Commits parameters to `design_state.json`, regenerates all outputs (`.xlsx`, `.docx`, `.pdf`, `.dxf`, `.ifc`, `.zip`) via `build_deliverables.py`, recalculates formulas with `soffice --headless`, enforces `-10` / `-3` turn flush alerts, and inspects CAD/PDF sheets on demand (`inspect_visual` at `150` DPI, `1280` px max, rolling 2-image eviction).
3. **Deterministic 0-Token Gate (`tools.audit_deliverables`):** Offline stdlib audit verifying expected deliverable paths, `.zip` CRCs, Excel XML cached `<v>` values and formula errors (`#REF!`, `#DIV/0!`), `NaN`/`Infinity`/`TODO`, DXF `EOF`, and IFC physical scale plus `ifcopenshell.validate(..., express_rules=True)`. Errors route directly back to the worker (`max_fix_turns=50`).
4. **Clean-Context Principal EoR Audit (`VERIFIER_SYSTEM`):** Fresh-context reviewer executes one consolidated read-only `/tmp/.ple_verify.py` (`max_verify_turns=18`, `max_fix_rounds=2`) to back-calculate loads, clearances, and cross-file agreement, returning `PASS` or a numbered Defect Register.

## Repository Layout & Configuration

| File | Role |
|---|---|
| `submission.yaml` | Competition manifest (`model_api: google-cloud/gemini-3.8-flash`, `ECONOMY_MODE: "1"`, `MAX_OUTPUT_TOKENS: "32768"`) |
| `serve.py` | WebSocket entrypoint binding `taskbridge.run` |
| `orchestrator.py` | 4-stage state machine (`ConversationRunner`, `solve_task`), `120k` cache-preserving compaction, turn-budget flushes |
| `tools.py` | Container bash/file/MCP tools, `inspect_visual`, `check_deliverables` / `audit_deliverables`, `collect_env_snapshot` |
| `llm_client.py` | Streaming client, Claude cache breakpoints, DeepSeek `reasoning_content` & Gemini `thought_signature` preservation, backoff retries |
| `prompts.py` | Concise role prompts (`FAST_WORKER_SYSTEM`, `WORKER_SYSTEM`, `VERIFIER_SYSTEM`, `SUMMARY_COMPACT_PROMPT`) |
| `config.py` | Centralized hyperparameters (`ECONOMY_MODE`, `DEFAULT_ECONOMY_EFFORT_HEAVY`, `COMPACT_AT_TOKENS`, `VERIFY_SHARE`, `MAX_VERIFY_TURNS`) |
| `taskbridge.py` | PLE WebSocket protocol v1 client & MCP relay |
| `tests/test_harness.py` | 9 offline unit tests covering config presets, caching, signatures, visual cropping, deliverable audits, and mock E2E |
| `artifacts/` | Complete unpacked outputs (`29/29 usable`, `159 MiB`, `703` files) exported via `eval/run.py` |

## Verification & Local Evaluation Disclosure

From the sibling `ple/` competition kit directory:

```bash
pytest ../ple-eor-harness/tests/ -v                     # 9 passed offline unit tests
uv run python -m kit validate ../ple-eor-harness        # manifest & egress check
uv run python -m kit artifacts ../ple-eor-harness       # 29/29 usable deliverables audit
uv run python -m kit check ../ple-eor-harness           # ready to submit (Docker smoke + MCP + build)
```

- **Local Dev & Judge Disclosure:** All 29 committed dev-set `artifacts/` were generated locally via `eval/run.py` using `deepseek/deepseek-flash` (through an external LiteLLM proxy without altering harness logic) and locally judged with `deepseek/deepseek-flash`. Stage 2 evaluation uses Google's gateway with the declared `google-cloud/gemini-3.8-flash` model.
