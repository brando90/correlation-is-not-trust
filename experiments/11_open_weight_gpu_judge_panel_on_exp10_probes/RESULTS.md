# Experiment 11 Results (2026-11-30): Open-weight GPU judge panel on frozen Experiment 10 probes

**Date:** 2026-11-30 (as of 2026-11-30)
**Preregistration:** [PREREG.md](PREREG.md) (committed before any GPU run)
**Status:** not run. No judge LLM calls, no score files, and no verdicts.

## Takeaway

Nothing has been estimated. `H11-proper`, `H11-order`, `H11-verb`, and `H11-ati-prospective` stay untested until `qwen36_27b`, `qwen3_coder_30b`, and `phi4_14b` finish on the frozen Experiment 10 probes (`121` batches, `603` judgments, seed `20261128`) under `RUBRIC_H1_EXP10`. The confirmatory comparison is still frozen `CONST_train` `RPS = 0.173910`, with `RPS`, `CE`, and `TVD` reported before Spearman and `ICC(A,1)`.

| Arm | Judge LLM | Harness | Status |
|---|---|---|---|
| `qwen36_27b` | `Qwen/Qwen3.6-27B` | vLLM `v0.21.0` on SNAP `skampere3` B200 | not run |
| `qwen3_coder_30b` | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | vLLM `v0.21.0` on SNAP `skampere3` B200 | not run |
| `phi4_14b` | `microsoft/phi-4` | vLLM `v0.21.0` on SNAP `skampere3` B200 | not run |

Extra API spend so far: `$0.00`.
