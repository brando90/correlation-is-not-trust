# Experiment 50. Testing a two-call decision rule on fresh dialogues (12-26-2026)

As of 12-26-2026, before any inference on these inputs. We know Experiments 44–49 and the reviewers' post hoc checks of residual instability and length on disagreements. These motivated the following falsification test. This is another sample from the same source as Experiment 48.

## Hypotheses

1. A two-order comparison using logit margins reduces preference error relative to both two expected ratings and resolving split comparisons by response length. It also reduces sensitivity to label exchange by more than 10 percentage points versus one comparison. Require all three improvements.
2. Changing labels still changes the selected response more than an identical repeat by over 10 points when the judge generates its answer freely, even allowing for unreadable verdicts.

## Data

Use the pinned [Helpful Base test data](../48_transfer_to_dialogues_start_26Dec2026/PREREG.md) from Anthropic HH-RLHF. After the same normalization, length restriction and deduplication by first turn and response, select eligible ranks 801 through 1600 of 2098, inclusive. No overlap with the first 800 in Experiment 48. Use the same assignment hash within this sample to put the preferred response first exactly 400 times. The manifest digest is 9fee3e4063e27ccb718045cb710564a7649036ff738c75682d4e1f46450fae52. Use the published preference for all 800 pairs, regardless of predictions. A single binary rate at 50% has approximate marginal 95% half-width 3.5 points. Training exposure, annotator independence and near-duplicates are unknown.

## Judge LLM and harness

Qwen/Qwen2.5-7B-Instruct at a09a35458c702b33eeacc393d103063234e8bc28. Transformers 4.55.4, PyTorch 2.7.0+cu126, bfloat16, SDPA, native chat template, one RTX A4000. This is a larger checkpoint within a tested family. Use the Experiment 48 prompt builder for the full eight combinations of response order, field name order and instruction order. The three bits index those three changes. Repeat 000 in a separate batch. Score each response on its own by the same five bare digits. In the pair calls use the raw first-step logits for bare A and B and also decode greedily over the full vocabulary for up to 16 tokens or end of sequence. Keep only A or B after removing special tokens and stripping whitespace. Anything else is unknown. No parse retries. Use left padding with attention masks. Select A on a restricted logit tie. Use one pass for both readouts. Repeats test numerical stability under changed batching.

## Outcomes and alternatives

Count choices by response identity. For each pair, average policies equally over both field assignments and both instruction orders. For a single comparison average over both text orders. Orient the B minus A logit difference toward response 2, changing its sign when the letters switch responses. Use the sign of the sum over both text orders. Compare with (a) the difference of the mean digits under the softmax over the five candidate logits and (b) the two restricted choices if unanimous, otherwise the longer reply by stripped character count. Assign half an error on a remaining tie. All three competing rules use two calls. Report input costs separately.

The first two primary contrasts are each alternative's error minus margin error. The third is the single-comparison switch fraction after label exchange minus residual margin instability. For the former average four comparisons per pair, holding text and instruction order fixed. For the latter average over both instruction orders and count strictly opposite summed choices under the two field assignments **or either sum equal to zero** as unstable. This penalizes indeterminacy. Report strictly opposite choices separately.

For generated choices use the same four comparisons and subtract the repeat difference (000 versus repeat). Bound the result from below by counting any exchange with an unknown as unchanged and any repeat with an unknown as changed. Reverse the assignments for the upper bound. Do not drop a pair.

## Inference and falsifiers

Take 20,000 paired bootstrap samples of 800 dialogues with replacement via NumPy default_rng(2026122651). Keep all presentations of a dialogue together. Use Bonferroni percentile intervals across the four primary quantities, tail 0.025/4, using the lower and upper endpoints of the identification bounds for the fourth quantity. The first claim requires the first three simultaneous lower endpoints strictly greater than 0, 0 and 0.10 respectively. Contradict it if any corresponding upper endpoint is strictly below its threshold. Otherwise leave unresolved. Evaluate the fourth interval separately against 0.10, with the same strict inequalities. Other intervals are marginal descriptive 95% intervals.

## Budget and stopping

8,800 planned requests including 1,600 individual ratings and 7,200 generated comparisons. No paid API or incremental charges. Batch cap 3,072 padded input tokens. Permit one technical retry per missing request and a reduced cap of 1,536 if memory requires it. Limit each execution to two hours, no interim reading of outcomes. Retain all prior successful requests. Withhold verdicts for any missing records.
