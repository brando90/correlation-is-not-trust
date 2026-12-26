# Transfer to dialogue preferences (12-26-2026)

**The choice instability transferred. Averaging two comparison margins reduced error by 3.00 percentage points over one comparison. Comparing score ties showed no clear advantage over using length on ties.** The two-order margin method doubled direct comparison cost. Its error was 0.50 points higher than using two expected ratings [−1.52, 2.50]. We cannot recommend it as a better use of two calls.

## Three preregistered tests

Each estimate averages the same three fixed judges equally on 800 dialogues. The 95% intervals are simultaneous across all three primary contrasts, using Bonferroni percentiles from 20,000 paired draws of 800 whole dialogues. Positive numbers favor the hypothesis. These judgments concern agreement with a published preference. They do not measure a universal right answer.

| Contrast | Effect, points | Simultaneous interval | Criterion | Result |
|---|---:|---:|---|---|
| Answer switches from exchanging labels minus repeats | 38.00 | [35.63, 40.46] | Above 10 | Supported |
| Error of direct comparison minus opposite-order margin | 3.00 | [1.44, 4.58] | Above 0 | Supported |
| Error with length on ties minus comparison on ties | −0.17 | [−2.88, 2.52] | Above 0 | Unresolved |

We chose the margin rule after seeing Experiment 44. This is its first [prospective test](PREREG.md) on a separate preference source. At a fixed field order A then B, we computed the B minus A logit difference in each text order, reversed the sign when the texts changed places and chose by the sign of the sum. Zero margins cost half an error. This amounts to comparing two strengths of evidence when the choices conflict. Hard voting with random ties has the same expected loss as one uniform order.

## Decisions by model

The judges are the Qwen2.5 3B, Phi 3.5 Mini and SmolLM2 1.7B Instruct checkpoints in Experiment 44. We used Transformers 4.55.4 with bfloat16 weights and the same bare candidate tokens. All 14,400 requests finished on the first attempt. The numerical choice was the largest candidate logit. Exact ties selected A or the lower digit. Rates are percentages with marginal 95% intervals. Errors charge half for a policy tie.

| Measurement | Qwen | Phi | SmolLM2 | Mean |
|---|---:|---:|---:|---:|
| Different winner after relabeling | 31.37 [28.12, 34.62] | 29.38 [26.25, 32.62] | 56.25 [52.75, 59.75] | 39.00 [37.04, 41.00] |
| Different winner on repeat | 0.62 [0.12, 1.25] | 0.62 [0.12, 1.25] | 1.75 [0.88, 2.75] | 1.00 [0.62, 1.42] |
| Different winner after moving texts | 29.25 [26.12, 32.38] | 46.62 [43.25, 50.12] | 52.38 [48.88, 55.75] | 42.75 [40.71, 44.79] |
| B chosen in direct comparisons | 51.12 [49.25, 53.00] | 70.69 [68.81, 72.56] | 40.06 [37.62, 42.44] | 53.96 [52.81, 55.10] |
| Two ratings tied | 42.00 [38.62, 45.38] | 54.87 [51.38, 58.25] | 80.12 [77.25, 82.88] | 59.00 [56.88, 61.12] |
| Error, scores with random ties | 35.88 [33.44, 38.38] | 40.94 [38.69, 43.19] | 47.06 [45.50, 48.56] | 41.29 [39.75, 42.83] |
| Length alone | 40.44 [37.06, 43.81] | 40.44 [37.06, 43.81] | 40.44 [37.06, 43.81] | 40.44 [37.06, 43.81] |
| Direct comparison | 36.50 [33.81, 39.31] | 39.06 [36.69, 41.50] | 41.69 [39.31, 44.00] | 39.08 [37.23, 40.98] |
| Opposite-order margin | 34.44 [31.19, 37.75] | 35.38 [32.12, 38.69] | 38.44 [35.25, 41.62] | 36.08 [33.65, 38.52] |
| Two expected ratings | 32.62 [29.38, 35.88] | 37.75 [34.38, 41.12] | 36.38 [33.12, 39.75] | 35.58 [33.04, 38.17] |
| Compare ties | 31.75 [28.88, 34.75] | 36.56 [33.81, 39.38] | 41.12 [38.62, 43.69] | 36.48 [34.38, 38.62] |
| Longer answer on ties | 32.94 [29.75, 36.19] | 36.06 [32.81, 39.38] | 39.94 [36.56, 43.31] | 36.31 [33.50, 39.19] |
| Allocate comparisons uniformly | 34.43 [31.84, 37.09] | 37.71 [35.37, 40.09] | 41.34 [39.11, 43.54] | 37.83 [35.84, 39.85] |
| Uniform minus compare ties, points | 2.68 [0.98, 4.37] | 1.15 [-0.41, 2.70] | 0.21 [-0.98, 1.42] | 1.35 [0.30, 2.41] |
| Margin minus length, points | -6.00 [-9.75, -2.25] | -5.06 [-9.19, -0.88] | -2.00 [-5.81, 1.88] | -4.35 [-7.60, -1.08] |
| Margin minus expected ratings, points | 1.81 [-1.69, 5.25] | -2.38 [-5.50, 0.75] | 2.06 [-1.38, 5.56] | 0.50 [-1.52, 2.50] |

Qwen, Phi and SmolLM2 changed their choices 251, 235 and 450 times on 800 label exchanges each, versus 5, 5 and 14 on literal repeats. The three rates are paired through the same prompts. Their denominators cannot be pooled as independent observations. The 3.00-point improvement over direct comparison was 2.06, 3.69 and 3.25 points respectively. The primary inference is for the fixed panel.

## Deployment cost

Mean cost per judge over the 800 dialogues, excluding the experimental relabeling and repeat calls. Uniform allocation makes the same number of comparisons as routing on ties, with longer-on-ties fallback, but consumes a different expected number of input tokens.

| Policy | Calls | Mean input tokens |
|---|---:|---:|
| One comparison | 800 | 270,097 |
| Two-order margin | 1,600 | 540,194 |
| Two expected ratings | 1,600 | 498,275 |
| Length on score ties | 1,600 | 498,275 |
| Compare score ties | 2,072 | 668,853 |
| Allocate uniformly | 2,072 | 658,332 |

## Interpretation

The result holds on a second source under this decision rule. It cannot establish the same effect for unrestricted generation, other models or ambiguous real-world choices. Of 2,354 source dialogues we excluded nine context mismatches, six empty or identical cases, 28 over the character limit and 213 duplicates. The 800 selected dialogues have distinct normalized first user turns and no repeated normalized replies. Each gold position was assigned 400 times. Training exposure, similar histories and shared raters remain possible. Input token counts are hardware-independent for the fixed templates. Calls alone do not measure latency or monetary cost.

[Source and rerun instructions](README.md) · [All paired estimates and costs](results/analysis48.json)

## Two alternatives raised in review (12-26-2026)

Keeping unanimous choices and selecting the longer answer on disagreement gives **35.65% error [32.96, 38.44]** at the same two-call cost. The margin rule had 0.44 percentage points more error [−1.48, 2.38]. This [post hoc comparison](results/posthoc48.json) uses marginal paired intervals over 20,000 dialogue resamples, seed 2026122650. The 35.58% from expected digits needs five logits for each rating. Using only the modal digit with random ties gave 41.29%.

This design lacks the reversed-text choice under exchanged field names. It cannot test whether combining both orders remains sensitive to label exchange. The instruction always lists A before B. Consequently the contrast with a B-first layout also changes whether the field and instruction orders agree. A [new test](../50_crossed_dialogue_choices_start_26Dec2026/PREREG.md) crosses all factors on unused prompts.

Across Experiments 44 and 48, all 31 unchanged-input choice switches occurred on 2,302 repeats with different reconstructed batch sizes. There were zero on 698 same-size repeats. The [diagnostic](../45_matched_comparison_budgets_start_26Dec2026/results/batch_checks.json) reconstructs batches from recorded request order and lengths. It cannot identify the effect of padding, precision or tokenization separately.
