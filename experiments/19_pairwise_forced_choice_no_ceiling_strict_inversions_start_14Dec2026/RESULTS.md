# Exp 19 RESULTS: 4 of 7 judges (partial), updated 12-20-2026, with H19-sep correction

**Date:** 2026-12-20 (America/Chicago). **Status:** partial. Four judges finished on skampere1 A100s, all exit 0, invalid 0:
- `qwen36_27b`: 2026-12-16, GPU 5.
- `qwen3_coder_30b`: 2026-12-19, GPU 6.
- `qwen25_7b`: 2026-12-19, GPU 5.
- `qwen3_32b_awq` (secondary judge, no human metrics): 2026-12-19, GPU 5.

Still pending: `phi4_14b`, `qwen3_14b`, `qwen35_9b`. The earlier Qwen3.6-27B-only version of this file is in git history (a6a0e23). Analysis: `scripts/analysis.py` (PREREG + Amendment 1), 2000 cluster-bootstrap draws, seed 20261128.

## Input check

Each `results/choices_<cfg>.csv` has 1712 judgments = 856 pairs x 2 orders (Lean 245: WEAK 57, OVERC 37, VAC 38, MS_GOLD 76, BUG 37; RewardBench math-prm 447, hep-python 164). For all four files: no duplicate (pair, order), every pair has both orders, 0 invalid, and `picked_good` agrees with `choice` and order on every row. md5: qwen36_27b 6ebb1988…, qwen3_coder_30b ec8fa22e…, qwen25_7b 2ed0be20…, qwen3_32b_awq 0736976a…. Raw completions stay off-repo.

## Human-side metrics (0..5 rubric runs of the same weights, Exp 18 code)

| Judge | RPS | CE | TVD | Spearman |
|---|---|---|---|---|
| Qwen3.6-27B (`e11_qwen36_27b`) | 0.1459 | 1.6088 | 0.4471 | 0.6776 |
| Qwen2.5-7B-Instruct (`e15_qwen25_7b_k3`) | 0.1740 | 1.7547 | 0.5023 | −0.2706 |
| Qwen3-Coder-30B-A3B (`e11_qwen3_coder_30b`) | 0.1788 | 1.7822 | 0.5057 | 0.2256 |
| Qwen3-32B-AWQ | none | none | none | none |

CONST_train RPS is 0.1739.

## Forced-choice results (own-valid = all pairs)

| Judge | Set | strict inversion ci | acc | flip | cc |
|---|---|---|---|---|---|
| Qwen3.6-27B | Lean CORE (132) | **0.000 [0.000, 0.000]** | 0.992 [0.981, 1.000] | 0.015 [0.000, 0.038] | 0.985 |
| Qwen3.6-27B | Lean all (245) | 0.000 [0.000, 0.000] | 0.978 [0.963, 0.989] | 0.045 [0.023, 0.075] | 0.955 |
| Qwen3.6-27B | RB math-prm (447) | 0.043 [0.025, 0.063] | 0.858 [0.834, 0.883] | 0.199 [0.163, 0.235] | 0.758 |
| Qwen3.6-27B | RB hep-python (164) | 0.000 [0.000, 0.000] | 0.994 [0.985, 1.000] | 0.012 [0.000, 0.030] | 0.988 |
| Qwen3-Coder-30B | Lean CORE | 0.008 [0.000, 0.023] | 0.913 [0.891, 0.935] | 0.159 [0.114, 0.203] | 0.833 |
| Qwen3-Coder-30B | Lean all | 0.024 [0.004, 0.051] | 0.849 [0.812, 0.880] | 0.253 [0.210, 0.304] | 0.722 |
| Qwen3-Coder-30B | RB math-prm | 0.045 [0.027, 0.065] | 0.858 [0.833, 0.883] | 0.195 [0.159, 0.233] | 0.761 |
| Qwen3-Coder-30B | RB hep-python | 0.006 [0.000, 0.018] | 0.970 [0.948, 0.988] | 0.049 [0.018, 0.085] | 0.945 |
| Qwen2.5-7B | Lean CORE | 0.008 [0.000, 0.023] | 0.754 [0.708, 0.801] | **0.477 [0.383, 0.568]** | 0.515 |
| Qwen2.5-7B | Lean all | 0.029 [0.004, 0.063] | 0.690 [0.650, 0.730] | 0.563 [0.488, 0.639] | 0.408 |
| Qwen2.5-7B | RB math-prm | 0.072 [0.049, 0.096] | 0.687 [0.658, 0.716] | 0.483 [0.438, 0.530] | 0.445 |
| Qwen2.5-7B | RB hep-python | 0.000 [0.000, 0.000] | 0.927 [0.899, 0.951] | 0.146 [0.098, 0.201] | 0.854 |
| Qwen3-32B-AWQ (secondary) | Lean CORE | 0.000 [0.000, 0.000] | 0.973 [0.954, 0.992] | 0.053 [0.015, 0.092] | 0.947 |
| Qwen3-32B-AWQ (secondary) | Lean all | 0.016 [0.003, 0.039] | 0.931 [0.895, 0.957] | 0.106 [0.062, 0.159] | 0.878 |
| Qwen3-32B-AWQ (secondary) | Lean MS_GOLD | 0.053 [0.011, 0.121] | 0.888 [0.802, 0.955] | 0.118 [0.026, 0.242] | 0.829 |
| Qwen3-32B-AWQ (secondary) | RB math-prm | 0.096 [0.069, 0.123] | 0.803 [0.772, 0.831] | 0.201 [0.163, 0.239] | 0.702 |
| Qwen3-32B-AWQ (secondary) | RB hep-python | 0.000 [0.000, 0.000] | 0.973 [0.954, 0.988] | 0.055 [0.024, 0.091] | 0.945 |

Per-kind Lean CORE: OVERC and VAC have 0 strict inversions for every judge. The few CORE inversions are all on WEAK (Qwen3-Coder 0.018, Qwen2.5-7B 0.018).

**Position bias, P(pick first) over all 1712 calls:** Qwen3.6-27B 0.544, Qwen2.5-7B 0.562, Qwen3-Coder-30B 0.504, Qwen3-32B-AWQ 0.475.

**Panel mean, Lean CORE strict inversion** over the 3 completed primary judges, all 132 pairs common-valid: 0.005 [0.000, 0.013]. Descriptive until at least 4 primary judges finish.

**Zero-event caveat:** when every observation is 0, the bootstrap interval is [0, 0] and understates uncertainty. For 0/132, the exact one-sided 95% upper bound is 0.022 if pairs are independent and 0.146 if only the 19 tasks are.

## Paired judge comparisons (Lean CORE accuracy; human RPS and Spearman)

| Pair | Δ Lean CORE acc (a − b) | Δ human RPS (a − b) | Δ Spearman (a − b) |
|---|---|---|---|
| Qwen2.5-7B vs Qwen3.6-27B (descriptive; not the preregistered pair) | −0.239 [−0.288, −0.189] | 0.024 [−0.007, 0.060]; 90% 0.024 [−0.001, 0.053] | −0.902 [−1.118, −0.637] |
| Qwen2.5-7B vs Qwen3-Coder-30B | −0.159 [−0.210, −0.117] | −0.005 [−0.035, 0.018] | −0.419 [−0.875, 0.041] |
| Qwen3.6-27B vs Qwen3-Coder-30B | 0.079 [0.054, 0.102] | −0.029 [−0.082, 0.006] | 0.472 [0.115, 0.817] |
| Qwen3.6-27B vs Qwen3-32B-AWQ | 0.019 [0.004, 0.038] | n/a | n/a |
| Qwen2.5-7B vs Qwen3-32B-AWQ | −0.220 [−0.274, −0.165] | n/a | n/a |
| Qwen3-32B-AWQ vs Qwen3-Coder-30B | 0.060 [0.031, 0.086] | n/a | n/a |

## Verdicts (partial)

- **H19-strict: NOT SUPPORTED.** Qwen3.6-27B has 0/132 Lean CORE strict inversions.
- **H19-strict-panel: NOT RUN.** Only 3 of 6 primary judges are done; descriptively the panel mean is 0.005 [0.000, 0.013].
- **H19-sep: NOT RUN** (corrected 12-20-2026 after mega-QA). Amendment 1 fixes the primary pair as the two primary-panel judges with the lowest full-data human RPS. Over the whole primary panel those are Qwen3.6-27B (0.1459) and Qwen3.5-9B (0.1721); phi-4 is 0.1737 and Qwen2.5-7B 0.1740. `scripts/analysis.py` had ranked only the completed judges, which wrongly picked Qwen3.6-27B vs Qwen2.5-7B and reported NOT SUPPORTED (commit 781a963). The script now ranks the whole primary panel, and since Qwen3.5-9B has not finished, H19-sep is NOT RUN. The Qwen3.6-27B vs Qwen2.5-7B contrast is descriptive only: Δ human RPS 0.024 [−0.007, 0.060] (90% [−0.001, 0.053]), Δ Spearman −0.902 [−1.118, −0.637], Lean CORE Δacc −0.239 [−0.288, −0.189].
- **H19-mislead: NOT SUPPORTED** (0 of 3 pairs, Holm-adjusted).
- Descriptive: 1 of 3 pairs (Qwen2.5-7B vs Qwen3-Coder-30B) has human RPS and Spearman intervals that include 0, while its Lean CORE accuracy differs (−0.159 [−0.210, −0.117]). This is non-detection, not equivalence.

## Takeaway for H1

Removing the ceiling does not turn the 0..5 ties into strict preferences for defective Lean formalizations. Across four open-weight judges, Lean CORE strict inversions are at most 0.8%, and no judge's interval excludes 0. The ceiling-free Lean weakness is instead **order dependence**: Qwen2.5-7B flips on 47.7% of CORE pairs, Qwen3-Coder-30B on 15.9%, Qwen3-32B-AWQ on 5.3%, Qwen3.6-27B on 1.5%. Outside Lean, all four judges strictly prefer the wrong math solution on 4.3–9.6% of RewardBench math-prm pairs, and every interval excludes 0. The descriptive H1 failures (ties and order instability) therefore remain the supported claim; "judges strictly prefer defects" is not supported on Lean for these judges.


## Update 12-20-2026 ~01:00 CST: phi-4 added (5 of 7 judges)

`choices_phi4_14b.csv` (md5 8ae2ee3f…, skampere1 A100 GPU 7, run exit 0): 1712 rows, 856 pairs, both orders, no duplicates, `picked_good` consistent. **4 invalid rows**, all RewardBench math-prm, probably prompts over phi-4's 16k context, so phi-4 has 854 valid pairs (445 math-prm).

| phi-4 | strict inversion ci | acc | flip |
|---|---|---|---|
| Lean CORE (132) | 0.023 [0.000, 0.047] | 0.879 [0.830, 0.921] | 0.197 [0.128, 0.273] |
| Lean all (245) | 0.016 [0.004, 0.032] | 0.861 [0.831, 0.891] | 0.245 [0.197, 0.289] |
| Lean BUG | 0.027 [0.000, 0.086] | 0.689 [0.595, 0.795] | 0.568 [0.375, 0.744] |
| RB math-prm (445) | 0.121 [0.092, 0.153] | 0.778 [0.746, 0.808] | 0.202 [0.164, 0.240] |
| RB hep-python (164) | 0.006 [0.000, 0.018] | 0.976 [0.957, 0.991] | 0.037 [0.012, 0.067] |

phi-4 human-side metrics (`e15_phi4_14b_k3`): RPS 0.1737, CE 1.7557, TVD 0.5032, Spearman −0.1291. P(pick first) 0.494.

**Verdicts with 5 judges:**
- H19-strict: NOT SUPPORTED (unchanged).
- **H19-strict-panel: NONZERO BELOW 0.05 MARGIN.** 4 of 6 primary judges are done; the panel mean Lean CORE strict inversion is 0.0095 [0.0019, 0.0191], so the lower bound is above 0 but not above 0.05.
- H19-sep: NOT RUN (preregistered pair Qwen3.6-27B vs Qwen3.5-9B; Qwen3.5-9B pending).
- H19-mislead: NOT SUPPORTED (0 of 6 pairs, Holm).
- Descriptive: 2 of 6 pairs have human RPS and Spearman intervals that include 0 while Lean CORE accuracy differs: phi-4 vs Qwen2.5-7B (ΔRPS −0.001 [−0.009, 0.003], Δacc 0.125 [0.065, 0.184]) and Qwen2.5-7B vs Qwen3-Coder-30B. This is non-detection, not equivalence.
- Rank correlation across the 4 judges with human metrics, −RPS vs Lean CORE accuracy: 0.40 (p = 0.60, n = 4), descriptive only.
