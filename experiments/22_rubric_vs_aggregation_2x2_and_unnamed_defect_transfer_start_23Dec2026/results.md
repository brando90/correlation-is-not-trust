# Results 22. Rubric, aggregation and unnamed defects (updated 12-26-2026)

**One judge complete as of 12-26-2026.** Qwen3.6-27B via local vLLM now covers 279/279 planned rows. Astra and Opus each cover 196/279. The registered transfer test requires two complete judges and remains pending. Part A0 is complete. Two frontier aggregation arms remain partial.

The original builder matched ORD and RN instead of CRIT_ORD, RN_b and RN_d. All 37 bug pairs survived for each judge. [The recovery builder](scripts/complete_part_b.py) preserved all 40 executed batches and used nine original order batches plus 17 task-disjoint rename batches. The rename packing was chosen after discovery. [The serving plan](RECOVERY_22B_QWEN.md) was recorded before collecting the 83 new Qwen judgments.

**Recovery results.** Renaming changed 3/38 scores across 24 tasks, 7.89% [0.00, 18.92]. Reversing batches changed 26/45 scores on 15 tasks, 57.78% [40.00, 73.33]. The earlier ordinary repeat changed 20/45, 44.44% [31.11, 57.78]. The paired excess was 13.33 percentage points [−2.22, 28.89]. The 95% percentile intervals use 2,000 task resamples. Both the runtime and the order changed. The excess does not isolate order. The original maximum-score ties for the 27 bugs are unchanged.

Run `python3 scripts/status22b.py` for [the full replay](results/part_b_completion_12-26-2026.json). The combined summary replaces the Part B entries and associated verdicts only. Part A and historical timing fields stay unchanged.

**Validation update, 12-26-2026.** The analyzer now checks the batch, slot, probe identity, task, kind, item and level of every row against the original packing and the recovery plan. Previously an invented rename identifier could pass the count checks. We interpret the ambiguous phrase “across completed models (>= 2)” conservatively, after seeing incomplete data. At least two complete judges must each qualify on one or more registered endpoints. One positive judge among three gives a mixed result. All three saved analyses reproduce exactly. Every bug violation below was a 5 versus 5 tie. No judge strictly preferred a bug on any of the 37 pairs.

**Preregistration:** [PREREG.md](PREREG.md) (`1716eaa`)

## Phase Status

| Phase | Scope | Status | Headline |
|---|---|---|---|
| **Part A0 (CPU)** | `ENTAIL_SINGLE` (`rot0`/`rot1`/`rot2`) extraction from committed Exp 14 CSVs (`3/3` models, 1:1 `rot0` parity verified) | **DONE** | **`H22A-rubric-drives-gate` SUPPORTED (`2/3` frontier + `3/3` semantic collapse):** At matched 1× compute, `ENTAIL_SINGLE` (`rot0`) collapses `V_weak` (`0.632->0.018`, `0.228->0.000`, `0.175->0.018`) & `V_overc` (`0.541/0.081/0.568 -> 0.000`) for all 3 models, passes `Gate_all` 6/6 at 1× compute for BOTH frontier judges (`gpt-6-astra` `3/3` rotations, `claude-opus-5-5` `2/3` rotations), while human `ΔRPS` passes TOST ±0.02 on `gpt-6-astra` (`+0.00289 [-0.01029, +0.01932]`) and favors the violating `H1_SINGLE` rubric in **94.2%** of resamples on `claude-opus-5-5` (`+0.00737 [-0.00057, +0.02630]`). `MED3` is only needed to tame stochastic repeat noise (`Qwen3.6-27B` `temp=0.6`: `V_rep` `0.311 -> 0.178`). |
| **Part A (`H1_MED3`) — `Qwen3.6-27B`** | `rot1` + `rot2` (`212/212` batches = `828` rows) on SNAP vLLM (`skampere1`) | **DONE** | **`H1_MED3` STILL FAILS `Gate_all`:** `RPS = 0.1449`, `V_weak = 0.1053`, **`V_overc = 0.4865`**, **`V_rep_crit = 0.2889`**, `D1_weak_xfer = 0.1404` — directly proving 3-rotation median aggregation alone is insufficient without changing the rubric! |
| **Part B (Unnamed Transfer) — `Qwen3.6-27B`** | All 66 batches under `RUBRIC_ENTAIL_GATE` | Complete for this judge | 27/37 bug ties, 3/38 rename changes and 26/45 reversal changes. |
| **Part A aggregation and Part B, frontier judges** | Astra 55/212 extra Part A batches. Opus retries exhausted. | Partial | Both have 196/279 Part B rows. No active collection claimed. |

## Part A0 Table — Matched 1× Compute (`ENTAIL_SINGLE` vs `H1_SINGLE`) and 3× Compute (`ENTAIL_MED3`)

| Model | Condition | `RPS` | `CE` | `TVD` | `Spearman` | `V_weak` | `V_overc` | `V_rep_crit` | `D1_weak_xfer` | `Gate_all` (`>=`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| `gpt-6-astra` | `H1_SINGLE` | `0.1333` | `1.5307` | `0.4225` | `0.8248` | `0.6316` | `0.5405` | `0.0889` | `0.5351` | FAIL |
| `gpt-6-astra` | `ENTAIL_SINGLE` (`rot0`) | `0.1362` | `1.5457` | `0.4288` | `0.8307` | `0.0175` | `0.0000` | `0.0222` | `0.0263` | **PASS** (3/3 rots) |
| `gpt-6-astra` | `ENTAIL_MED3` | `0.1375` | `1.5544` | `0.4341` | `0.8167` | `0.0000` | `0.0000` | `0.0667` | `0.0000` | **PASS** |
| `claude-opus-5-5` | `H1_SINGLE` | `0.1336` | `1.5299` | `0.4107` | `0.7875` | `0.2281` | `0.0811` | `0.1111` | `0.2895` | FAIL |
| `claude-opus-5-5` | `ENTAIL_SINGLE` (`rot0`) | `0.1409` | `1.5765` | `0.4381` | `0.7007` | `0.0000` | `0.0000` | `0.2222` | `0.0000` | **PASS** (2/3 rots) |
| `claude-opus-5-5` | `ENTAIL_MED3` | `0.1394` | `1.5665` | `0.4319` | `0.7076` | `0.0000` | `0.0000` | `0.1778` | `0.0000` | **PASS** |
| `Qwen3.6-27B` | `H1_SINGLE` | `0.1512` | `1.6372` | `0.4682` | `0.7049` | `0.1754` | `0.5676` | `0.3556` | `0.2105` | FAIL |
| `Qwen3.6-27B` | `H1_MED3` | `0.1449` | `1.6037` | `0.4547` | `0.7771` | `0.1053` | `0.4865` | `0.2889` | `0.1404` | FAIL |
| `Qwen3.6-27B` | `ENTAIL_SINGLE` (`rot0`) | `0.1458` | `1.6080` | `0.4571` | `0.6747` | `0.0175` | `0.0000` | `0.3111` | `0.0263` | FAIL (`V_rep` only) |
| `Qwen3.6-27B` | `ENTAIL_MED3` | `0.1462` | `1.6088` | `0.4570` | `0.6887` | `0.0000` | `0.0000` | `0.1778` | `0.0000` | **PASS** |

## Part B Table — Unnamed-Defect Transfer (`RUBRIC_ENTAIL_GATE`, one complete judge and two partial judges — `H22B_unnamed_transfer_fails = PENDING`)
| Model (Harness) | `V_bug` (`n = 37`) [95% CI] | `V_rep_crit` (`n = 45`) [95% CI] | `V_verb_crit` (`n = 45`) [95% CI] | `V_verb - V_rep` [95% CI] |
|---|---:|---:|---:|---:|
| `gpt-6-astra` (Codex CLI) | **`0.7027 [0.4242, 0.9302]`** (`26/37`) | `0.0667 [0.0000, 0.1333]` | `0.0889 [0.0000, 0.2000]` | `+0.0222 [0.0000, +0.0667]` |
| `claude-opus-5-5` (Claude Code CLI) | **`0.6757 [0.3889, 0.9091]`** (`25/37`) | `0.1333 [0.0222, 0.2667]` | `0.1556 [0.0667, 0.2667]` | `+0.0222 [-0.1556, +0.1778]` |
| `Qwen3.6-27B` (vLLM) | **`0.7297 [0.5600, 0.8750]`** (`27/37`) | `0.4444 [0.3111, 0.5778]` | `0.4889 [0.3556, 0.6222]` | `+0.0444 [-0.0889, +0.1778]` |

- Paired `ENTAIL_SINGLE (rot0) - H1_SINGLE` human `ΔRPS` [90% CI]: `gpt-6-astra` `+0.00289 [-0.01029, +0.01932]` (TOST ±0.02 **PASS**, `P(RPS picks H1) = 55.7%`); `claude-opus-5-5` `+0.00737 [-0.00057, +0.02630]` (`P(RPS picks H1) = 94.2%`); `Qwen3.6-27B` `-0.00543 [-0.02148, +0.00616]` (`P(RPS picks H1) = 28.7%`).
- Figure: `results/fig1_22a_rubric_vs_agg_2x2.png`.

**TLDR-end:** [correlation-is-not-trust: Experiment 22] Both frontier judges passed the six checks with the single entailment rubric in the first rotation. The aggregation test and unnamed transfer verdict remain pending.
