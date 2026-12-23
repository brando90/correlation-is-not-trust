# Results 24 (2026-12-23): Non-Lean DICES-350 Selection, Power/MDE & Cross-Domain CPU Stress Tests

**Status:** COMPLETE (finished 2026-12-23 00:46 CST)
**Last updated:** 2026-12-23 00:54 CST
**Preregistration:** [PREREG.md](PREREG.md) (`1716eaa`) · **Full report:** [RESULTS.md](RESULTS.md)

## Phase Status

| Sub-study | Scope | Status | Headline |
|---|---|---|---|
| **24A** | DICES-350 disjoint selection (`R=200`) + same-weights decoding TOST | DONE | `HUMAN+PROP` cuts `V_mean4` `0.1216 -> 0.0835` (raises `V_ord - V_rep` `-0.0026 -> +0.0941`); `Qwen3.6` decoding passes TOST ±0.005 (`ΔRPS -0.00047`) while `ΔV_ord = -0.070 [-0.160, +0.020]` (`H24A-decoding-tost` FALSIFIED). |
| **24B** | DICES-350 power/MDE + Exp 20E complete all-3-pairs resolution | DONE | DICES-350 `opus` vs `astra` needs `~731` convs for 80% human-RPS power (`31.1%` @ `n=200`) vs `~184` for `Δ(V_ord-V_rep)`; all 3 Lean Exp 20E pairs need `~1,897–2,402` human tasks. |
| **24C** | RewardBench `math-prm` 7-judge inversion anatomy & majority vote | DONE | `H24C-ensemble-nonzero` **SUPPORTED**: 7-judge majority still strictly inverts `37/447 = 8.28% [5.82%, 10.96%]` (Fleiss' $\kappa = 0.3407$, mean Jaccard `0.2416`). |

**TLDR-end:** [correlation-is-not-trust: Exp 24 complete] Completed all three non-Lean / cross-domain CPU stress tests (24A–24C, `pytest` 2/2 PASS): DICES-350 human RPS has 31.1% power at `n=200`, all 3 Exp 20E Lean pairs need `~1,897–2,402` human tasks, and a 7-judge majority vote still strictly inverts `8.28% [5.82%, 10.96%]` of RewardBench `math-prm` pairs.
