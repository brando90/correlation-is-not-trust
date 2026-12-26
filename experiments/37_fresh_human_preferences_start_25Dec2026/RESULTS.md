# Qwen scored answers better than it compared them (12-25-2026)

**Status:** DONE. **Last updated:** 12-26-2026 00:13 CST.

Qwen3.5 9B Q4_K_M via Ollama 0.40.8 had 31.00% expected error when it compared ties, against 45.00% when it compared every pair. The registered paired difference was −14.00 percentage points [−18.25, −9.75] on 200 held-out prompts. This clears the +1 point preservation margin for this model, interface and sample. The comparison baseline had a striking preference for B. Against scores alone, the improvement was only 2.25 points [0.00, 4.50], including zero. The data support no general claim that comparing ties improves on scores alone.

[Protocol](PREREG.md) and [manifest](results/manifest.json) frozen in [be8c324](https://github.com/brando90/correlation-is-not-trust/commit/be8c324304c69aa4b702e51ada47e4a39007887a). [Numerical predictions and votes](results/panel.csv) · [All estimates](results/summary.json) · [Execution receipt](results/execution.json) · [Independent reproduction checks](review/REPRODUCTION.md).

## Data and execution

These are new judgments of existing public responses and preferences from [NVIDIA HelpSteer2 and HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a), Wang et al., CC BY 4.0. Neither answer had the maximum helpfulness rating. Both came from the original data, without an experimenter edit. They may still differ little in quality. Source annotations do not establish independent generators, different rater identities, factual truth or absence from pretraining. All 264 prompts and 528 responses are distinct after normalization and disjoint from earlier experiments 27 and 31. We fitted only on 64 development prompts. The held-out set contains 160 other training-split prompts and 40 validation-split prompts. The split labels describe the source release.

| Phase | Status | Evidence |
|---|---|---|
| Input reconstruction | DONE | All 1,056 blinded requests matched independently. |
| Single-model inference | DONE | 1,056/1,056 valid in 1,056 attempts. No continuation. Reported totals of 642,717 input and 3,012 output tokens. |
| Comparison model | DONE | 528/528 valid OpenAssistant DeBERTa-v3-large-v2 scores, Transformers 4.57.2 on CPU. Of these, 108/528 (20.45%) exceeded the 512-token window and were truncated. |
| Paired evaluation | DONE | All 200 test prompts, 10,000 paired bootstrap resamples within source strata. |

The first automatic tokenizer loader stopped before inference. The successful CPU run used the same local tokenizer files and special tokens through DebertaV2TokenizerFast. Both arms finished within their original limits, with zero extra charges. [Timing contingency](CONTINUATION.md) was never used. We analyzed the two completed journals together. No human was recruited.

## Errors on the same prompts

A score tie incurs half an error. A direct comparison is evaluated in both orders and receives their mean error. An order reversal therefore costs half. One uniformly sampled order has the same expected loss. Intervals are marginal 95% paired prompt bootstrap intervals. The one-point criterion applies only to the first row's last column.

| Population | Prompts | Scores only | Always compare | Compare ties | Ties minus always in points |
|---|---:|---|---|---|---|
| All held out | 200 | 33.25% [29.00, 37.50] | 45.00% [42.00, 47.75] | 31.00% [26.50, 35.50] | -14.00 [-18.25, -9.75] |
| Training split | 160 | 33.12% [28.44, 37.81] | 45.94% [42.81, 49.06] | 31.87% [26.88, 36.88] | -14.06 [-18.75, -9.38] |
| Validation split | 40 | 33.75% [25.00, 42.50] | 41.25% [33.75, 47.50] | 27.50% [17.50, 37.50] | -13.75 [-22.53, -3.75] |
| Strong preference | 120 | 30.00% [24.58, 35.42] | 44.17% [40.42, 47.92] | 29.17% [23.33, 35.00] | -15.00 [-20.42, -9.17] |
| Helpful rating agrees | 146 | 31.51% [26.71, 36.64] | 44.52% [41.44, 47.60] | 30.14% [25.00, 35.62] | -14.38 [-19.52, -9.25] |
| Helpful rating tied | 46 | 40.22% [31.52, 48.91] | 46.74% [40.22, 53.26] | 35.87% [26.09, 45.65] | -10.87 [-18.48, -4.35] |
| Helpful rating opposes | 8 | 25.00% [6.25, 43.75] | 43.75% [31.25, 50.00] | 18.75% [0.00, 37.50] | -25.00 [-43.75, -6.25] |

Among 97 strict decisions, keeping scores retained 15 errors and avoided 43 expected comparison errors. The difference, 28/200, accounts for the entire 14-point gain. Among 103 tied pairs, comparison incurred 47 expected errors versus 51.5 from random tie breaking. The comparison judge picked B in 364/400 orders (91%). On 164/200 prompts it chose B twice, selecting a different answer after reversal. The remaining 36 had consistent choices and eight were consistently wrong. There were no A/A pairs. This motivates the [label swap](../42_choice_label_reversal_start_25Dec2026/PREREG.md).

Against 699 individual votes, with equal weight per prompt and half error for indifference, scores lost 35.53% [31.78, 39.25], comparisons 45.93% [43.58, 48.18], and comparing ties 33.68% [29.68, 37.73]. The paired difference from always comparing was −12.25 points [−16.05, −8.45]. Longer answers won 63.0% [56.5, 69.5] of aggregate preferences with random tie breaking. The single-response scores preferred the longer answer 57.25% [52.5, 62.0] of the time by that convention.

## Equal-budget comparison

| Policy on 200 test prompts | Score calls | Comparison calls | Total calls from scratch | Expected errors |
|---|---:|---:|---:|---:|
| Scores only | 400 | 0 | 400 | 66.50 |
| Direct, one random order | 0 | 200 | 200 | 90.00 |
| Direct, both orders | 0 | 400 | 400 | 90.00 |
| Compare ties, one random order | 400 | 103 | 503 | 62.00 |
| Compare ties, both orders | 400 | 206 | 606 | 62.00 |
| Uniform allocation, one random order | 400 | 103 | 503 | 78.475 |
| Uniform allocation, both orders | 400 | 206 | 606 | 78.475 |

Uniform allocation uses exactly 80 of 160 and 23 of 40 pairs for comparisons, regardless of the scores. Its expected error exceeds targeted tie resolution by 8.24 points [5.93, 10.25]. Call counts for selective or one-order policies are counterfactual. They save comparisons when scores already exist, but add total calls from scratch. No latency savings were measured.

## Choosing the judge

We selected between two learned systems only. The response-length rule is a baseline. RPS measures ordinal forecast error against human helpfulness. Decisions are evaluated against direct preferences. Lower loss is better. Development RPS is cross-validated within four folds. Test uncertainty below holds the fits and selected judges fixed.

| Score | Development Spearman | Development RPS | Development choice error | Test Spearman | Test choice error [95%] |
|---|---:|---:|---:|---:|---|
| Qwen | 0.3575 | 0.1261 | 42.19% | 0.3621 | 33.25% [29.00, 37.50] |
| DeBERTa | 0.1361 | 0.1383 | 40.62% | 0.2533 | 46.50% [39.50, 53.50] |
| Length | 0.1458 | 0.1427 | 50.00% | 0.2536 | 37.00% [30.50, 43.50] |

| Score | Test RPS [95%] | RPS minus constant | Cross-entropy [95%], nats | Cross-entropy minus constant |
|---|---|---|---|---|
| Constant | 0.1455 [0.1364, 0.1548] | — | 1.2899 [1.2440, 1.3369] | — |
| Qwen | 0.1323 [0.1237, 0.1413] | -0.0132 [-0.0192, -0.0072] | 1.2739 [1.2308, 1.3194] | -0.0159 [-0.0466, 0.0145] |
| DeBERTa | 0.1417 [0.1335, 0.1499] | -0.0038 [-0.0061, -0.0016] | 1.3197 [1.2827, 1.3570] | 0.0298 [0.0132, 0.0461] |
| Length | 0.1417 [0.1333, 0.1501] | -0.0038 [-0.0064, -0.0012] | 1.3202 [1.2823, 1.3581] | 0.0303 [0.0127, 0.0473] |

Correlation and RPS chose Qwen. Development choice error chose DeBERTa by one expected error on 64 prompts. On test data, that choice cost 13.25 additional points [5.00, 21.50] versus either alternative. This is a counterexample to assuming that selecting by the observed decision loss must help. [Experiment 39](../39_judge_selection_uncertainty_start_25Dec2026/RESULTS.md) repeats selection to show how much depends on the development sample. Qwen's RPS beats the fitted constant, while its cross-entropy interval includes zero for the difference. DeBERTa is an older reward model with a smaller input window. Generalization to a large panel remains open.

## What the rating filter changes (12-26-2026)

**Cross-entropy conclusions depend on how the forecast handles the excluded rating.** In a reviewer-requested sensitivity analysis we refit the models for the four possible human helpfulness ratings. The preregistered analysis above allowed all five categories, even though our filter excludes rating 4 on all 528 responses. The penalty on the unused threshold assigned 5.70%, 5.40% and 5.57% average probability to rating 4 for Qwen, DeBERTa and length. The smoothed constant put 0.38% there. The registered estimates remain correct for those particular forecasts. The apparent disadvantage for DeBERTa and length reverses under the refit.

We used only the original 64 development pairs for fitting. On 200 test pairs, the four-category constant scored 0.1940 RPS and 1.2860 nats. Each row gives the paired difference from that constant with a 95% interval. Negative favors the fitted model. The first RPS column averages over three thresholds. The second divides the same sum by four to match the scale of the registered result.

| Score | RPS difference, divisor 3 | RPS difference, divisor 4 | Cross-entropy difference, nats |
|---|---|---|---|
| Qwen | −0.0193 [−0.0280, −0.0106] | −0.0145 [−0.0210, −0.0080] | −0.0749 [−0.1079, −0.0418] |
| DeBERTa | −0.0061 [−0.0099, −0.0024] | −0.0046 [−0.0074, −0.0018] | −0.0251 [−0.0422, −0.0083] |
| Length | −0.0063 [−0.0106, −0.0021] | −0.0047 [−0.0079, −0.0016] | −0.0262 [−0.0450, −0.0082] |

The development RPS criterion still chose Qwen. This refit changes neither the raw predictions nor policy errors. Filtering human labels did not remove ceiling effects in the judge. Qwen gave the maximum score on 225/400 held-out responses, accounting for 80/103 ties. DeBERTa truncated at least one answer on 63/200 prompts. Its error was 52.38% on these pairs and 43.80% elsewhere, a descriptive split with different prompt compositions.

The [sensitivity output](results/support37.json) comes from `python3 scripts/support37.py`. A second optimizer with a different parameterization reproduced losses and intervals to within 0.000004. The original and alternative fits use the same prompt draws. The 37 and 42 analyses use different registered seeds for repeated baselines, so some interval endpoints differ slightly.

## Reproduction

With the public source files available at HS2_DIR, use `python3 scripts/test_inputs.py`. From the numerical files alone run `python3 scripts/analyze37.py`, `python3 scripts/bounds37.py` and `python3 -m pytest -q scripts/test_decisions.py`. See [the protocol](PREREG.md) for the inference settings. The predictions and direct votes were frozen before test analysis. Each bootstrap interval conditions on these predictions.

**TLDR-end:** [correlation-is-not-trust: fresh preferences] Comparing ties beat an order-sensitive comparison baseline. Its improvement over scores alone remains uncertain.
