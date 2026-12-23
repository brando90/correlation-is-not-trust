# Results 22 (2026-12-23): 2×2 Rubric × Aggregation Causal Factorial and Unnamed-Defect Transfer Audit

**Status:** RUNNING (started 2026-12-23 00:42 CST)
**Last updated:** 2026-12-23 00:42 CST
**Preregistration:** [PREREG.md](PREREG.md)

## Phase Status

| Phase | Scope | Status | Notes |
|---|---|---|---|
| **Part A0 (CPU)** | `ENTAIL_SINGLE` (`rot0`/`rot1`/`rot2`) extraction from committed Exp 14 CSVs (`3/3` models) | PENDING | Zero new model calls |
| **Part A (`H1_MED3`) — `gpt-6-astra`** | `rot1` + `rot2` (`212` batches) on `stanford-codex` | PENDING | Chained on `skampere1` |
| **Part A (`H1_MED3`) — `claude-opus-5-5`** | `rot1` + `rot2` (`212` batches) on `stanford-claude` | PENDING | Chained on `skampere1` |
| **Part A (`H1_MED3`) — `Qwen3.6-27B`** | `rot1` + `rot2` (`212` batches) on SNAP vLLM | PENDING | Overnight GPU poller |
| **Part B (Unnamed Transfer)** | `BUG`/`RN`/`ORD`/`VERB` under `RUBRIC_ENTAIL_GATE` (`66` batches × 3 models) | PENDING | Chained after Part A |

**TLDR-end:** [correlation-is-not-trust: Exp 22 preregistered and initialized] Preregistered 2×2 rubric-vs-aggregation factorial and unnamed-defect transfer audit; ready for Part A0 CPU extraction and prospective runs.
