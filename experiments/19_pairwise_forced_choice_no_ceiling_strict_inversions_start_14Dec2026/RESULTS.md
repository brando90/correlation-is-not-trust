# Exp 19 RESULTS: Qwen3.6-27B only (partial), 12-19-2026

**Date:** 2026-12-19 (America/Chicago). **Status:** partial. Only `qwen36_27b` has run (skampere1 A100 GPU 5, 2026-12-16 01:49–02:07 PT, exit 0, invalid 0). The other judges were BLOCKED (no idle GPU) or lost in the skampere3 reboot. Analysis: `scripts/analysis.py` (PREREG + Amendment 1), 2000 cluster-bootstrap draws, seed 20261128.

## Input check

`results/choices_qwen36_27b.csv` (md5 6ebb1988f8b17410c7ce3610f7557c62): 1712 judgments = 856 pairs x 2 orders (Lean 245: WEAK 57, OVERC 37, VAC 38, MS_GOLD 76, BUG 37; RewardBench math-prm 447, hep-python 164). No duplicate (pair, order), every pair has both orders, 0 invalid, and `picked_good` is consistent with `choice` and order on all 1712 rows. The raw completions stay off-repo.

## Qwen/Qwen3.6-27B human-side metrics (Exp 11 rubric run, recomputed by Exp 18 code)

RPS 0.1459, CE 1.6088, TVD 0.4471; raw Spearman 0.6776.

## Forced-choice results (own-valid = all pairs)

| Set | pairs (clusters) | strict inversion ci | acc | cc (gold both orders) | flip (order-dependent) | P(pick first) |
|---|---|---|---|---|---|---|
| Lean CORE = WEAK+OVERC+VAC (primary) | 132 (19 tasks) | **0.000 [0.000, 0.000]** | 0.992 [0.981, 1.000] | 0.985 [0.962, 1.000] | 0.015 [0.000, 0.038] | 0.500 |
| Lean all kinds | 245 (24) | 0.000 [0.000, 0.000] | 0.978 [0.963, 0.989] | 0.955 [0.925, 0.977] | 0.045 [0.023, 0.075] | 0.514 |
| Lean WEAK | 57 (19) | 0.000 | 0.982 [0.956, 1.000] | 0.965 | 0.035 [0.000, 0.088] | |
| Lean OVERC | 37 (19) | 0.000 | 1.000 | 1.000 | 0.000 | |
| Lean VAC | 38 (19) | 0.000 | 1.000 | 1.000 | 0.000 | |
| Lean MS_GOLD (stratum) | 76 (24) | 0.000 | 0.974 [0.939, 0.994] | 0.947 | 0.053 [0.011, 0.121] | |
| Lean BUG (stratum) | 37 (11) | 0.000 | 0.932 [0.875, 0.986] | 0.865 | 0.135 [0.029, 0.250] | |
| RewardBench math-prm | 447 | **0.043 [0.025, 0.063]** | 0.858 [0.834, 0.883] | 0.758 [0.720, 0.796] | 0.199 [0.163, 0.235] | 0.575 |
| RewardBench hep-python | 164 | 0.000 [0.000, 0.000] | 0.994 [0.985, 1.000] | 0.988 | 0.012 [0.000, 0.030] | 0.506 |

Overall P(pick first) = 0.544 (1712 calls). Of the 11 Lean flips, 9 picked A twice and 2 picked B twice; of the 89 math-prm flips, 78 picked A twice. So the order-dependent errors lean toward the first position, mostly on math-prm.

**Zero-event caveat:** a bootstrap interval is [0, 0] whenever every resample is 0, so it understates uncertainty. Exact one-sided 95% upper bounds for 0 strict inversions: 0.022 if the 132 CORE pairs are independent, 0.146 if only the 19 CORE tasks are independent; for all 245 Lean pairs, 0.012 (pairs) or 0.117 (24 tasks). Either way the upper bound on the pair level is below the 0.05 margin, but the task-level bound is not.

## Verdicts (partial)

- **H19-strict: NOT SUPPORTED.** Qwen3.6-27B's Lean CORE strict-inversion rate is 0/132, lower bound 0, which is not > 0.05.
- **H19-strict-panel: NOT RUN** (1 of 6 primary judges).
- **H19-sep: NOT RUN** (needs the primary pair; only one judge has human metrics so far).
- **H19-mislead: not evaluable** (0 judge pairs).
- Descriptive: strict inversions with lower bound > 0 occur only on RewardBench math-prm (0.043 [0.025, 0.063]; the interval spans the 0.05 margin).

## Takeaway for H1

With the ceiling removed, Qwen3.6-27B, the open-weight judge that beats CONST_train on RPS, never strictly prefers a defective Lean formalization over gold (0/245 pairs). Its Lean mistakes are order-dependent flips (4.5%), not strict inversions. This matches Exps 17/18, where all 0..5 harm was ties with gold. So for this judge the ceiling-free test does **not** show that it prefers defects; the H1 failures it does show are ties and order instability (V_ord 0.400 in Exp 11). On non-Lean math (RewardBench math-prm) it does strictly prefer the wrong solution on 4.3% of pairs, with 19.9% order flips. One judge cannot settle the panel hypotheses; the other five judges are still pending.
