# Experiment 48. Transfer to a separate source of human choices (12-26-2026)

As of 12-26-2026. Before model calls on this sample, we know Experiments 37–46 and have not opened Experiment 47 outcomes. We chose the order-averaged margin because it improved on one comparison for two models in unadjusted analyses of 44. This is a prospective test on a second source. It cannot rule out exposure during training.

## Hypotheses and falsifiers

Use three separate tests on the equal-weight mean of the same three fixed judges.

1. Exchanging labels increases chosen-answer changes over exact repeats by more than 10 percentage points.
2. Averaging the signed logit margin over opposite text orders lowers error compared with a comparison in one uniformly selected order.
3. Comparing only tied scores lowers error compared with taking the longer answer on ties.

Define a gain as comparator error minus proposed error. Support an individual prediction if the simultaneous lower bound exceeds its threshold (.10, 0, 0). A simultaneous upper bound strictly below that threshold contradicts it. Otherwise call it unresolved. Report every outcome.

## Data

Use [Anthropic HH-RLHF](https://huggingface.co/datasets/Anthropic/hh-rlhf/tree/09be8c5bbc57cb3887f3a9732ad6aa7ec602a1fa/helpful-base) Helpful Base test only. The reference is the published chosen continuation. No direct scalar ratings are available here. Require exactly matching dialogue histories before the final assistant turn, both nonempty distinct replies and at most 3,000 combined stripped characters. Sort by the salted hash of normalized history, drop repeated normalized first human turns and repeated responses, then take the first 800. Put the chosen answer first for the 400 smallest independent assignment hashes, second for the rest. Keep all 800 regardless of content or preference gap. Supply the common conversation as the user field. The exact construction and 2,098 eligible rows are fixed by sample48.py and manifest SHA-256 18d2c81771a6d6b340319a1c3fe1a1ad856bb2194faac367eb4739e5a96d4b7e. The worst-case approximate marginal binomial half-width on 800 prompts is 3.5 points. Overlap of raters, answer generators or related conversations is unknown.

## Models and harness

Use Experiment 44's Transformers 4.55.4 bfloat16 restricted-token protocol and exact revisions of Qwen2.5 3B Instruct, Phi 3.5 Mini Instruct and SmolLM2 1.7B Instruct, on RTX A4000 GPUs. The sole changes to the collector are provenance, inputs and request subset. Score both replies, present the initial and reversed text orders with fields A then B, change the field names only in the initial order, and repeat the initial comparison in another forward pass. The instruction always ends in B. These are cells s1, s2, 000, 100, 010 and rep. Codes refer to relative response, field and instruction orders. Choose the largest bare candidate logit with digit or letter order resolving exact ties.

## Metrics and baselines

Count answer changes, not literal letter changes. Compare 000 with 010 and subtract the 000 versus rep change. Use equal probability for 000 and 100 in single-comparison policies. The signed margin favors response 2 and changes orientation with presentation. Choose by the sign of the sum across 000 and 100. Charge half an error for zero. Include the same-cost alternative of two independent expected ratings under the digit softmax, two modal ratings with random ties, length alone, and the uniform comparison allocation with length fallback of Experiment 45 (recompute each judge's tie fraction in every draw). Include paired margin versus length and expected ratings, tie comparison versus uniform, B rates, order effects and token costs. Include no repeat or 010 cell in policy losses. Give marginal 95% intervals as descriptive estimates.

Resample all 800 prompts with replacement 20,000 times via NumPy default_rng(2026122649). Keep each prompt's models, calls and policies together. Give Bonferroni percentile intervals for the three primary means using tail probability 0.025/3. A fixed-panel average does not imply all three model effects share its direction. This analysis does not identify a judge population or correct for selecting among datasets.

## Cost and stopping

4,800 calls per model, 14,400 total, maximum two hours per model and one technical retry per missing request. No paid inference and no interim outcome inspection. With missing calls withhold the verdict.
