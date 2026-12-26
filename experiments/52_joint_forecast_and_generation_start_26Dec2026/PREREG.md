# Matched rating forecasts and generated choices (12-26-2026)

As of 12-26-2026, before any new model calls. We know Experiments 44, 47 and 50. We chose Qwen2.5-7B-Instruct after seeing its readable generated choices in 50. This tests another checkpoint on known items. It is not an independent replication across model families or samples.

## Hypothesis and falsifier

The same judge forecasts the aggregate helpfulness rating better than both the training constant and response length and still changes the selected response under field exchange over ten percentage points more often than on a repeat. Use simultaneous 95% intervals across the three contrasts. Require every lower endpoint to exceed its threshold strictly (0, 0 and 0.10). Contradict the joint claim if any upper endpoint is strictly below its threshold. Otherwise leave unresolved. Withhold decisions on missing requests.

## Data and model

Reuse the exact [Experiment 44](../44_multifamily_replication_start_26Dec2026/PREREG.md) public HelpSteer2 cohort, ordinal calibration and requests. The manifest SHA-256 is 07c9fab4b5d86abd1a49a6a64a71840f244d5a8cee93bbb4c248131dffdc0209. The frozen blind payload has SHA-256 f83186c97820778e5ec1392da27c7f720c019d5b6611367f6d89cbe1938c0560. The first 64 prompts (128 responses) fit the rating forecasts. Evaluate on all remaining 200 (400 responses). The two responses to each prompt stay together. The cohort conditions on a directional preference and a restricted range of human ratings. No new human labels.

Use Qwen/Qwen2.5-7B-Instruct revision a09a35458c702b33eeacc393d103063234e8bc28 as in Experiment 50. One RTX A4000 on SNAP. Transformers 4.55.4, PyTorch 2.7.0+cu126, SDPA and bfloat16. Use the native chat template with the exact Experiment 44 user content. Use 528 individual calls to obtain the bare 0–4 logits. Take the first maximum as the rating. In the test fold generate a choice on all eight combinations of response, field and instruction order and a separate repeat of 000. Allow greedy full-vocabulary generation for 16 tokens or until termination. Strip special tokens and surrounding whitespace. Only A or B alone is valid. No parse retries. Save the logits of bare A and B from the same call for descriptive comparisons.

## Baselines and metrics

Use the frozen four-category ordinal calibration of Experiment 44 for both rating and raw character-count features. Fit on development only. Use its empirical constant, averaged ranked probability score (RPS) across three thresholds, and mean loss over the two responses to each prompt. Primary gains are constant RPS minus model RPS and length RPS minus model RPS.

For the generated choices hold each text and the instruction fixed, swap the two field names and measure whether the selected response changes. Average four switches per prompt, then subtract the switch for 000 versus its repeat. For a conservative lower bound treat unreadable exchanges as agreement and unreadable repeats as disagreement. Reverse for the upper bound. Include all 200 prompts. The threshold is the same ten points used in 44 and 50. Additional policy losses (on published preference), instruction and position changes, and coverage are descriptive only.

## Inference

Use 20,000 paired draws of 200 test prompts with replacement (NumPy default_rng seed 2026122652). Hold development fits fixed. Use Bonferroni percentile intervals with tails 0.025/3, taking the lower quantile of lower bounds and the upper quantile of upper bounds when needed. Separately resample development and test with replacement, refitting the forecasts in each of 1,000 paired draws (seed 2026122653). Report marginal 95% sensitivity intervals. No comparison between model sizes enters the decision.

## Cost and stopping

2,328 requests including 1,800 generated choices. Use the existing local weights and no billed services. Initial limit of 3,072 padded tokens per batch, 1,536 if memory requires it. Permit one technical retry per missing request with the original journal and retain every successful request. Limit each execution to two hours and withhold outcomes until collection ends.
