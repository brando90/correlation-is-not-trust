# Three families on fresh prompts (12-26-2026)

**All three judges changed the chosen answer much more often when the same texts exchanged labels than on an identical repeat.** Qwen and Phi also forecast the helpfulness ratings better than a constant on these same 200 test prompts. SmolLM2's rating advantage is uncertain. This is a result about restricted first-token decisions. See [Experiment 47](../47_generated_verdicts_start_26Dec2026/RESULTS.md) for unconstrained generation and [Experiment 48](../48_transfer_to_dialogues_start_26Dec2026/RESULTS.md) for a second dataset.

## Registered tests

All judges ran through Transformers 4.55.4 and PyTorch 2.7.0+cu126 with bfloat16 weights on RTX A4000 GPUs. We used the Instruct checkpoints pinned in the [protocol](PREREG.md). All 6,984 planned calls succeeded on their first attempt. Each model scored 528 responses, made 1,600 choices and repeated 200 choices. For each prompt the eight layouts cross text order, field order and instruction order. The four label comparisons change only the letters attached to the texts. A fixed letter now picks a different answer.

Intervals below are simultaneous 95% Bonferroni percentile intervals for six contrasts, from 20,000 draws of 200 whole prompts. The criterion for excess switches required each model's lower endpoint to exceed 10 percentage points. Rating gain means constant minus calibrated ranked probability score (RPS), averaged over the three thresholds of the four observed rating levels. The empirical constant has RPS 0.2143. Both it and the ordinal calibration use the separate 64 development prompts.

| Judge | Label switches / 800 | Repeat switches / 200 | Excess, points | RPS gain |
|---|---:|---:|---:|---:|
| Qwen2.5 3B | 317 | 0 | 39.63 [34.63, 44.88] | 0.0181 [0.0024, 0.0340] |
| Phi 3.5 Mini | 498 | 0 | 62.25 [56.79, 67.50] | 0.0113 [0.0013, 0.0228] |
| SmolLM2 1.7B | 477 | 7 | 56.13 [49.50, 62.50] | 0.0021 [-0.0009, 0.0053] |

Zero repeat changes in 200 prompts allows an independent-prompt exact two-sided upper limit of 1.83%. The bootstrap alone cannot express this uncertainty. Repeating a deterministic computation checks numerical stability in different batches. It does not estimate sampling variability from generating explanations. Exact candidate ties select A. The fraction of tied A/B logits varies by model. The excess rates also exceed ten points if every label comparison involving tied logits is assigned zero switches and every repeat involving tied logits is assigned a switch, at the point-estimate level (see sensitivity below).

## Other measurements

The following are marginal 95% intervals. Percentages refer to test decisions unless otherwise indicated. Error uses the aggregate numerical preference. Every policy averages all admissible layouts. A zero combined margin gets half an error. The two-vote hard decision has the same expected error as one uniform comparison when a split is randomized. The margin uses the magnitude of the difference between the two restricted logits, oriented toward response 2.

| Measure | Qwen2.5 3B | Phi 3.5 Mini | SmolLM2 1.7B |
|---|---:|---:|---:|
| B chosen | 54.438 [52.375, 56.500] | 79.750 [77.688, 81.750] | 56.563 [52.875, 60.250] |
| A/B logit ties | 1.625 [1.062, 2.250] | 0.938 [0.500, 1.438] | 11.375 [9.750, 13.062] |
| Changed by instruction | 40.125 [36.250, 44.125] | 23.750 [21.125, 26.375] | 33.125 [29.125, 37.250] |
| Changed by text order | 57.875 [53.625, 62.000] | 75.000 [71.625, 78.250] | 71.375 [67.625, 75.000] |
| Same modal score | 47.500 [40.500, 54.500] | 91.000 [87.000, 94.500] | 97.000 [94.500, 99.000] |
| Error, scores and random ties | 39.250 [34.500, 44.000] | 47.000 [45.000, 49.000] | 49.500 [48.250, 50.750] |
| Length alone | 42.000 [35.500, 49.000] | 42.000 [35.500, 49.000] | 42.000 [35.500, 49.000] |
| Length on score ties | 36.500 [30.000, 43.000] | 41.500 [34.500, 48.500] | 42.000 [35.500, 49.000] |
| One direct comparison | 42.688 [39.500, 45.875] | 45.750 [43.500, 48.000] | 46.438 [43.875, 48.938] |
| Compare score ties | 37.312 [32.250, 42.438] | 44.438 [41.625, 47.250] | 46.375 [43.625, 49.062] |
| Uniform matched allocation | 39.439 [34.857, 43.940] | 45.368 [43.080, 47.613] | 46.304 [43.745, 48.766] |
| Two expected ratings | 38.000 [31.500, 45.000] | 45.000 [38.000, 52.000] | 41.000 [34.500, 48.000] |
| Average margin, exchange names | 40.562 [36.375, 44.688] | 42.688 [38.625, 46.812] | 45.938 [42.125, 49.688] |
| Average margin, exchange texts | 39.062 [34.062, 44.062] | 40.562 [35.250, 45.875] | 45.375 [40.812, 49.938] |
| Compare ties minus direct, points | -5.375 [-9.313, -1.437] | -1.312 [-2.937, 0.313] | -0.062 [-0.812, 0.750] |
| Compare ties minus length on ties, points | 0.812 [-3.500, 5.000] | 2.938 [-3.937, 9.625] | 4.375 [-2.313, 10.938] |
| Compare ties minus uniform, points | -2.127 [-4.992, 0.750] | -0.930 [-2.461, 0.653] | 0.071 [-0.675, 0.900] |
| Text exchange margin minus direct, points | -3.625 [-6.812, -0.437] | -5.188 [-9.250, -1.188] | -1.062 [-4.250, 2.063] |
| Cross-entropy gain, nats | 0.067 [0.023, 0.110] | 0.034 [-0.004, 0.073] | 0.011 [-0.0002, 0.0235] |

Comparing tied scores showed no clear gain over length on ties or uniform allocation in any family. The two-order margin improved on one direct comparison for Qwen and Phi by marginal intervals only. These intervals do not account for selecting a policy from this table. In [Experiment 48](../48_transfer_to_dialogues_start_26Dec2026/PREREG.md) we test the margin prospectively. Comparisons here are conditional on the chosen pool. We did not verify model training exposure, rater independence or independence of the answer generators. Three recognized commentary prefixes in the 264-prompt pool disagreed with numerical direction, including one test item. We kept all prompts. All numerical majorities agreed with the published direction.

## Costs and sensitivity

Counts are for deploying a policy on the 200 test prompts, excluding development and repeat controls. Expected input tokens average over layouts. A comparison includes both answers, so matching calls need not match tokens.

| Policy | Qwen calls / tokens | Phi calls / tokens | SmolLM2 calls / tokens |
|---|---:|---:|---:|
| Direct | 200 / 145,060.0 | 200 / 160,154.5 | 200 / 152,182.0 |
| Scores | 400 / 207,074.0 | 400 / 224,468.0 | 400 / 217,583.0 |
| Compare ties | 495 / 277,821.5 | 582 / 371,874.5 | 594 / 365,069.5 |
| Uniform budget | 495 / 275,977.5 | 582 / 370,208.6 | 594 / 365,199.5 |
| Margin position | 400 / 290,120.0 | 400 / 320,309.0 | 400 / 304,364.0 |

Resampling development and test separately and refitting on each of 1,000 draws gave marginal 95% RPS gain intervals of [0.0053, 0.0307] for Qwen, [0.0035, 0.0211] for Phi, [−0.0032, 0.0069] for SmolLM2 and [−0.0054, 0.0168] for length. The conditional point gain for length was 0.0068. We did not establish superiority over length on this forecast criterion.

- Qwen2.5 3B has 300/800 unambiguous switches and at most 2/200 repeat switches if exact ties are unresolved. The minimum excess is 36.50 points.
- Phi 3.5 Mini has 496/800 unambiguous switches and at most 2/200 repeat switches if exact ties are unresolved. The minimum excess is 61.00 points.
- SmolLM2 1.7B has 393/800 unambiguous switches and at most 35/200 repeat switches if exact ties are unresolved. The minimum excess is 31.63 points.

These are post hoc missingness bounds without sampling uncertainty. [Full numerical record](results/analysis44.json) includes each cell, both bootstrap variants and all paired contrasts.

## Review checks (12-26-2026)

The two-order margin rule still reversed its chosen answer across label assignments on **108/400, 106/400 and 79/400** comparisons for Qwen, Phi and SmolLM2. These are strictly opposite sums. The pooled change was 24.42% [21.75, 27.17]. We counted 164/1,200 cases involving zero margins in the denominator only. The two instruction layouts on each prompt stayed together in 20,000 post hoc paired resamples. [Arithmetic and intervals](../48_transfer_to_dialogues_start_26Dec2026/results/posthoc48.json).

Phi gave 379/400 individual responses a three. SmolLM2 gave 392/400 a three. Their tied modal scores on 182 and 194 pairs leave little resolution. For Phi the gains over length on RPS and over the constant on cross-entropy both have marginal intervals crossing zero. All three direct comparison error estimates exceed that of length alone by point estimate, with uncertain differences.

Even when we kept both the reconstructed batch size and padded width fixed, the label changes persisted on 148/392, 226/367 and 246/405 matched comparisons. Swapping both field names and instruction order, keeping the two aligned, switched answers on 29.75% [25.50, 34.25], 48.25% [43.00, 53.50] and 38.50% [33.25, 43.75] of comparisons. The subsets are observational. We cannot attribute numerical drift to any one implementation choice. [Batch analysis](../45_matched_comparison_budgets_start_26Dec2026/results/batch_checks.json) uses 20,000 whole-prompt draws and marginal 95% intervals.
