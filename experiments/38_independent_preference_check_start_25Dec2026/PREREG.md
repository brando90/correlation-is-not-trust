# An external annotation check on the disputed cases (12-25-2026)

Registered retrospective analysis as of 12-25-2026. Experiment 32C's ten disputed cases, exploratory categories and ten planned controls were known. We froze the original groups from the saved adjudication packet before computing their separate preference outcomes. This check cannot recover missing blinded factual adjudication.

## Hypothesis

The human preference panel favors the response that received the lower human correctness rating more frequently among the ten joint judge disagreements than among the ten planned controls.

## Data and labels

Freeze [20 IDs](results/frozen_ids.json), all 87 Experiment 31A IDs, and [NVIDIA HelpSteer2](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a) validation, preference and individual disagreement files under CC BY 4.0. The three gzip files have SHA-256 values 610eeb5289494d613c4c0f70aade2df8df0b499f3a24e76d232f74e6909d010a, a5cd48600fb7a330cf0ccc8f59051e24e8f236907c379f42eff1ba18da55204b and 53435e0e2926620bf08ce91f278d7368ee6903f416a47764fe8839f3b71b3ab4, respectively. Pair IDs encode the higher then lower correctness row numbers. Require exact prompt and unordered response match and preserve orientation. Stop on ambiguous joins. Record missing IDs and ties explicitly. Positive strength means response 2 wins. Human preferences were collected separately from correctness labels. We have no rater identifiers or evidence for within-person consistency. Require zero prompt overlap with Experiment 37.

## Decisions and uncertainty

Primary measure is the fraction of ten prompts per group where the separately released aggregate preference strictly favors the lower-correctness answer. Report exact binomial 95% intervals for counts conditional on selection. Bound missing labels by zero and one, keeping ties as zero on this strict endpoint. Use a two-sided Fisher exact comparison at 0.05 on matched observations. Require the expected direction, complete groups, and p below 0.05 for support. A significant reverse direction contradicts the hypothesis. Otherwise inconclusive. These are selected controls rather than a random sample, so inference is descriptive within the design.

Also report individual raw preference votes averaged within prompt (half credit for indifference), strict preferences by the historical 32C categories, and the fraction of cross-rater comparisons strictly preferring the nominally lower answer using its original individual correctness ratings. Give equal weight to prompts. For all 87, compare the two-order loss of each judge relative to original correctness labels versus strict aggregate preferences where available. Use paired percentile 95% intervals, resampling prompts 10,000 times, seed 20261225. No claim that preference measures factual truth. No new agreement labels may be substituted for original labels.

## Models, baselines and cost

Only saved GPT-6 Astra via Codex and Claude Opus 5.5 via Claude Code choices from Experiment 31A. Baseline is the human ordering by correctness. This is a CPU join with zero model calls, new annotations or charges.
