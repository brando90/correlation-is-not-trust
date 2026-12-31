# Experiment 58 Results: Larger-n Preference-Arm Native-Think Excess Follow-up — 12-30-2026

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results.md>

Date: 2026-12-30
**Last updated:** 12-30-2026 23:16 CST
**Status:** RUNNING (GPU inference on mercury2; no scored verdict yet)

PREREG commit (frozen BEFORE any Exp 58 model call, Scientific Rigor 12): [`e106014`](https://github.com/brando90/correlation-is-not-trust/commit/e106014)
Harness / model: `Qwen/Qwen3-14B`, stateless `vLLM 0.17.1`, `T=0`, `bf16`, TP=4 on mercury2 A4000 GPUs `0,1,3,5`. Extra spend `$0.00`.

## Phase table
| Phase | Status |
|---|---|
| PREREG freeze | DONE (`e106014`) |
| Cohort plan | DONE (`200` Exp-57-disjoint preference pairs; `2,000` planned calls) |
| GPU inference | RUNNING (tmux `cint_exp58`; first scored bare calls observed `64/1000` valid at launch) |
| Analysis / crosscheck | PENDING |

## Results
none yet. A first launch collided with Compel Exp 10 on GPUs `0,1,3,4` and was torn down before any scored call. The current launch uses GPUs `0,1,3,5` with no Compel overlap.

**TLDR-end:** [correlation-is-not-trust: Exp 58] Inference running on mercury2; harvest by Minute 45.
