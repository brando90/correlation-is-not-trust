# Exp 19 RESULTS: all 7 judges complete, 12-20-2026

**Date:** 2026-12-20 (America/Chicago). **Status:** complete. All 6 primary judges and the secondary `qwen3_32b_awq` finished on skampere1 A100s, all exit 0. This file supersedes the partial versions (a6a0e23, 781a963, ada7651), which stay in git history. Analysis: `scripts/analysis.py` (PREREG + Amendment 1, with the 12-20-2026 fix to the primary-pair selection), 2000 cluster-bootstrap draws, seed 20261128.

## Input check

Each `results/choices_<cfg>.csv` has 1712 judgments = 856 pairs x 2 orders. All have both orders for every pair, no duplicates, and consistent `picked_good`. Invalid rows: 0 for every judge (1712 valid judgments, 856 valid pairs each). Before the 12-20-2026 math-prm rerun, phi-4 had 4 invalid rows, both orders of the affected pairs rb__math-prm__4799 and rb__math-prm__5007 (854 valid pairs, 445 math-prm); the rerun with the fixed builder returned valid answers for all 4. Raw completions stay off-repo.

## Human-side metrics (0..5 rubric runs of the same weights, Exp 18 code; CONST_train RPS 0.1739)

| Judge | RPS | CE | TVD | Spearman |
|---|---|---|---|---|
| Qwen3.6-27B | 0.1459 | 1.6088 | 0.4471 | 0.6776 |
| Qwen3.5-9B | 0.1721 | 1.7467 | 0.5009 | 0.2188 |
| phi-4 | 0.1737 | 1.7557 | 0.5032 | −0.1291 |
| Qwen2.5-7B | 0.1740 | 1.7547 | 0.5023 | −0.2706 |
| Qwen3-Coder-30B | 0.1788 | 1.7822 | 0.5057 | 0.2256 |
| Qwen3-14B | 0.1923 | 1.8563 | 0.5151 | −0.2111 |
| Qwen3-32B-AWQ (secondary) | none | none | none | none |

## Forced choice (own-valid pairs)

| Judge | Lean CORE ci | Lean CORE flip | Lean CORE acc | Lean all ci | RB math ci | RB code ci | P(pick first) |
|---|---|---|---|---|---|---|---|
| Qwen3.6-27B | 0.000 [0.000, 0.000] | 0.015 [0.000, 0.038] | 0.992 [0.981, 1.000] | 0.000 [0.000, 0.000] | 0.038 [0.022, 0.058] | 0.000 [0.000, 0.000] | 0.554 |
| Qwen3-32B-AWQ | 0.000 [0.000, 0.000] | 0.053 [0.015, 0.092] | 0.973 [0.954, 0.992] | 0.016 [0.003, 0.039] | 0.101 [0.074, 0.128] | 0.000 [0.000, 0.000] | 0.481 |
| Qwen3-14B | 0.000 [0.000, 0.000] | 0.167 [0.105, 0.227] | 0.917 [0.886, 0.947] | 0.004 [0.000, 0.013] | 0.152 [0.119, 0.186] | 0.006 [0.000, 0.018] | 0.503 |
| Qwen3-Coder-30B | 0.008 [0.000, 0.023] | 0.159 [0.114, 0.203] | 0.913 [0.891, 0.935] | 0.024 [0.004, 0.051] | 0.043 [0.025, 0.063] | 0.006 [0.000, 0.018] | 0.511 |
| Qwen2.5-7B | 0.008 [0.000, 0.023] | 0.477 [0.383, 0.568] | 0.754 [0.708, 0.801] | 0.029 [0.004, 0.063] | 0.060 [0.038, 0.083] | 0.000 [0.000, 0.000] | 0.573 |
| Qwen3.5-9B | 0.000 [0.000, 0.000] | 0.326 [0.263, 0.383] | 0.837 [0.808, 0.868] | 0.000 [0.000, 0.000] | 0.110 [0.083, 0.139] | 0.006 [0.000, 0.018] | 0.478 |
| phi-4 | 0.023 [0.000, 0.047] | 0.197 [0.128, 0.273] | 0.879 [0.830, 0.921] | 0.016 [0.004, 0.032] | 0.119 [0.089, 0.150] | 0.006 [0.000, 0.018] | 0.496 |

**Panel mean, Lean CORE strict inversion**, all 6 primary judges, all 132 CORE pairs common-valid: **0.0063 [0.0013, 0.0127]**.

**Zero-event caveat:** an all-zero bootstrap gives [0, 0]. For 0/132 the exact one-sided 95% upper bound is 0.022 if pairs are independent and 0.146 if only the 19 tasks are.

## Preregistered pair for H19-sep: Qwen3.6-27B vs Qwen3.5-9B

- Δ human RPS (Qwen3.5-9B − Qwen3.6-27B): full-sample 0.0262; bootstrap mean 0.023 [−0.009, 0.059]; 90% interval [−0.003, 0.053], which is not inside ±0.02, so equivalence is not established.
- Δ Spearman: full-sample −0.4588; bootstrap mean −0.437 [−0.738, −0.091]. Spearman separates the pair, in the same direction as Lean accuracy.
- Δ Lean CORE accuracy: −0.155 [−0.184, −0.126].

## Verdicts

- **H19-strict: NOT SUPPORTED.** Qwen3.6-27B has 0/132 Lean CORE strict inversions.
- **H19-strict-panel: NONZERO BELOW 0.05 MARGIN.** The panel mean is 0.0063 [0.0013, 0.0127]: strict inversions exist but are rare, below the 0.05 margin.
- **H19-sep: NOT SUPPORTED.** On the preregistered pair, human RPS equivalence within ±0.02 is not established, although Lean CORE accuracy differs clearly.
- **H19-mislead: NOT SUPPORTED** (0 of 15 pairs, Holm-adjusted).
- Descriptive: 6 of 15 pairs have human RPS and Spearman intervals that include 0 while Lean CORE accuracy differs (non-detection, not equivalence). Rank correlation across the 6 judges, −RPS vs Lean CORE accuracy: 0.03 (p = 0.96, n = 6), descriptive only.

## Takeaway for H1

Removing the 5/5 ceiling does not reveal judges that strictly prefer defective Lean formalizations. Lean CORE strict inversions are 0–2.3% per judge, and the panel mean is 0.63%. The ceiling-free Lean weakness is order dependence: CORE flip rates range from 1.5% (Qwen3.6-27B) to 47.7% (Qwen2.5-7B). Outside Lean, every judge strictly prefers the wrong math solution on 3.8–15.2% of RewardBench math-prm pairs. Descriptive H1 (ties with gold and order instability despite good human agreement) stands; a strong "judges prefer defects" reading is not supported on Lean. On the preregistered pair, human RPS does not detectably separate two judges whose Lean forced-choice accuracy differs by 0.155, but Spearman does separate them.

## Post-hoc notes (12-20-2026, final mega-QA)

- **RewardBench prompt-builder bug, fixed and rerun (12-20-2026).** `scripts/run_pairwise_vllm.py` built prompts with chained `.replace()` calls, so a literal `{a}` or `{b}` inside a math question or response was replaced by a candidate response. Checked against the public RewardBench filtered split: 35 of 447 math-prm pairs are affected; 0 of 164 hep-python pairs and 0 of 245 Lean pairs. The builder now interpolates in one pass, and the 35 affected math-prm prompts were rerun for all 7 judges with the fixed builder on skampere1 (70 prompts per judge, exit 0, 0 invalid, 0 missing). Only those 70 rows per judge were replaced in `results/choices_<cfg>.csv`; all Lean and hep-python rows are byte-for-byte unchanged. math-prm strict inversion, before rerun -> after rerun (own-valid pairs): Qwen3.6-27B 0.043 [0.025, 0.063] -> 0.038 [0.022, 0.058]; Qwen3-Coder-30B 0.045 [0.027, 0.065] -> 0.043 [0.025, 0.063]; Qwen2.5-7B 0.072 [0.049, 0.096] -> 0.060 [0.038, 0.083]; Qwen3-32B-AWQ 0.096 [0.069, 0.123] -> 0.101 [0.074, 0.128]; Qwen3.5-9B 0.112 [0.085, 0.141] -> 0.110 [0.083, 0.139]; phi-4 0.121 [0.092, 0.153] (445 pairs) -> 0.119 [0.089, 0.150] (447 pairs); Qwen3-14B 0.152 [0.119, 0.186] -> 0.152 [0.119, 0.186]. Every judge's lower CI bound stays above 0. The math result is unchanged in substance and stays descriptive: math-prm has no human-agreement validation in this study.
- **Other Lean strata.** On the 76 MS_GOLD pairs, strict inversion is 0.053 [0.011, 0.121] for the secondary Qwen3-32B-AWQ (the only non-CORE Lean stratum with CI lower bound > 0), 0.066 [0.000, 0.145] for Qwen3-Coder-30B and 0.026 [0.000, 0.063] for Qwen2.5-7B; the other four judges have 0. BUG pairs: at most 0.108 (Qwen2.5-7B).
- **Panel events.** The panel mean 0.0063 = 5 events / 792 judge-pair slots, from 4 of 19 tasks; its nonzero lower bound comes from resampling those few clusters.
- **Bootstrap means.** Point estimates printed as 0.023 (ΔRPS) and −0.437 (ΔSpearman) for the H19-sep pair are means of the bootstrap draws; the full-sample values are 0.0262 and −0.4588.
- **Decoding.** Per Amendment 1 item 8, the human-side metrics come from 0..5 rubric runs with different decoding and format, so H19-sep and H19-mislead test validation transfer.
- **Partial-analysis rule.** The PREREG said that if fewer than 4 primary judges completed by 2026-12-14 12:00 PT, the analysis would run on what completed and be labeled partial. The committed partial results are dated 12-19-2026 (first judge a6a0e23, four judges 781a963), and the last three judges (Qwen3-14B, Qwen3.5-9B, phi-4) were committed by 12-20-2026 01:13 CST.
