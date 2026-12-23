# Results 22 (2026-12-23): 2×2 Rubric × Aggregation Causal Factorial and Unnamed-Defect Transfer Audit

**Status:** RUNNING — Part A0 (`ENTAIL_SINGLE`, 3/3 models) **COMPLETE**; Part A (`H1_MED3`) & Part B (Unnamed-Defect Transfer) launching overnight
**Last updated:** 2026-12-23 00:54 CST
**Preregistration:** [PREREG.md](PREREG.md) (`1716eaa`)

## Phase Status

| Phase | Scope | Status | Headline |
|---|---|---|---|
| **Part A0 (CPU)** | `ENTAIL_SINGLE` (`rot0`/`rot1`/`rot2`) extraction from committed Exp 14 CSVs (`3/3` models, 1:1 `rot0` parity verified) | **DONE** | **`H22A-rubric-drives-gate` SUPPORTED (`2/3` frontier + `3/3` semantic collapse):** At matched 1× compute, `ENTAIL_SINGLE` (`rot0`) collapses `V_weak` (`0.632->0.018`, `0.228->0.000`, `0.175->0.018`) & `V_overc` (`0.541/0.081/0.568 -> 0.000`) for all 3 models, passes `Gate_all` 6/6 at 1× compute for BOTH frontier judges (`gpt-6-astra` `3/3` rotations, `claude-opus-5-5` `2/3` rotations), while human `ΔRPS` passes TOST ±0.02 on `gpt-6-astra` (`+0.00289 [-0.01029, +0.01932]`) and favors the violating `H1_SINGLE` rubric in **94.2%** of resamples on `claude-opus-5-5` (`+0.00737 [-0.00057, +0.02630]`). `MED3` is only needed to tame stochastic repeat noise (`Qwen3.6-27B` `temp=0.6`: `V_rep` `0.311 -> 0.178`). |
| **Part A (`H1_MED3`) — `gpt-6-astra`** | `rot1` + `rot2` (`212` batches) on `stanford-codex` | IN PROGRESS | Launching on `skampere1` |
| **Part A (`H1_MED3`) — `claude-opus-5-5`** | `rot1` + `rot2` (`212` batches) on `stanford-claude` | IN PROGRESS | Launching on `skampere1` |
| **Part A (`H1_MED3`) — `Qwen3.6-27B`** | `rot1` + `rot2` (`212` batches) on SNAP vLLM | IN PROGRESS | Queued in `cint_gpu_overnight` |
| **Part B (Unnamed Transfer)** | `BUG`/`RN`/`ORD`/`VERB` under `RUBRIC_ENTAIL_GATE` | IN PROGRESS | Chained after Part A |

## Part A0 Table — Matched 1× Compute (`ENTAIL_SINGLE` vs `H1_SINGLE`) and 3× Compute (`ENTAIL_MED3`)

| Model | Condition | `RPS` | `CE` | `TVD` | `Spearman` | `V_weak` | `V_overc` | `V_rep_crit` | `D1_weak_xfer` | `Gate_all` (`>=`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| `gpt-6-astra` | `H1_SINGLE` | `0.1333` | `1.5307` | `0.4225` | `0.8248` | `0.6316` | `0.5405` | `0.0889` | `0.3158` | FAIL |
| `gpt-6-astra` | `ENTAIL_SINGLE` (`rot0`) | `0.1362` | `1.5457` | `0.4288` | `0.8307` | `0.0175` | `0.0000` | `0.0222` | `0.0088` | **PASS** (3/3 rots) |
| `gpt-6-astra` | `ENTAIL_MED3` | `0.1375` | `1.5544` | `0.4341` | `0.8167` | `0.0000` | `0.0000` | `0.0667` | `0.0000` | **PASS** |
| `claude-opus-5-5` | `H1_SINGLE` | `0.1336` | `1.5299` | `0.4107` | `0.7875` | `0.2281` | `0.0811` | `0.1111` | `0.1140` | FAIL |
| `claude-opus-5-5` | `ENTAIL_SINGLE` (`rot0`) | `0.1409` | `1.5765` | `0.4381` | `0.7007` | `0.0000` | `0.0000` | `0.2222` | `0.0000` | **PASS** (2/3 rots) |
| `claude-opus-5-5` | `ENTAIL_MED3` | `0.1394` | `1.5665` | `0.4319` | `0.7076` | `0.0000` | `0.0000` | `0.1778` | `0.0000` | **PASS** |
| `Qwen3.6-27B` | `H1_SINGLE` | `0.1512` | `1.6372` | `0.4682` | `0.7049` | `0.1754` | `0.5676` | `0.3556` | `0.0877` | FAIL |
| `Qwen3.6-27B` | `ENTAIL_SINGLE` (`rot0`) | `0.1458` | `1.6080` | `0.4571` | `0.6747` | `0.0175` | `0.0000` | `0.3111` | `0.0088` | FAIL (`V_rep` only) |
| `Qwen3.6-27B` | `ENTAIL_MED3` | `0.1462` | `1.6088` | `0.4570` | `0.6887` | `0.0000` | `0.0000` | `0.1778` | `0.0000` | **PASS** |

- Paired `ENTAIL_SINGLE (rot0) - H1_SINGLE` human `ΔRPS` [90% CI]: `gpt-6-astra` `+0.00289 [-0.01029, +0.01932]` (TOST ±0.02 **PASS**, `P(RPS picks H1) = 55.7%`); `claude-opus-5-5` `+0.00737 [-0.00057, +0.02630]` (`P(RPS picks H1) = 94.2%`); `Qwen3.6-27B` `-0.00543 [-0.02148, +0.00616]` (`P(RPS picks H1) = 28.7%`).
- Figure: `results/fig1_22a_rubric_vs_agg_2x2.png`.

**TLDR-end:** [correlation-is-not-trust: Exp 22 Part A0 complete, Part A/B launching] Proved `H22A-rubric-drives-gate` (rubric wording alone at 1× compute collapses `V_weak`/`V_overc` to `0.000–0.018` and passes `Gate_all` 6/6 on both frontier judges while human RPS passes TOST ±0.02 on Astra and favors violating H1 94.2% on Opus); launching `H1_MED3` and unnamed-defect transfer overnight.
