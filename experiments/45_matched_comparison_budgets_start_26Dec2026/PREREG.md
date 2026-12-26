# Experiment 45. Allocating comparisons when scores tie (12-26-2026)

As of 12-26-2026. Registered retrospective analysis. We know the earlier score and choice results from Experiments 32–36, the human label overlap from 38 and the length controls on different samples from 37, 42 and 43. We have not evaluated this matched comparison against individual votes. Freeze this file before computing the new contrasts. Record changes in a dated amendment.

## Hypothesis

On the fixed four-model panel, ordinary comparison on score ties reduces disagreement with individual human preferences both against spending the same number of comparisons uniformly and against breaking score ties by length alone.

## Properties and metrics

For each prompt let p be the fraction of individual preference votes for the response with lower published correctness, counting indifference as half. Let q be the probability the policy chooses that response. Expected disagreement is p(1−q) + (1−p)q. This charges half for an indifferent vote. Give all prompts equal weight regardless of voter count, then average equally across the four fixed judges. Agreement with preferences is distinct from factual correctness.

Let S choose the larger isolated score and randomize equally on ties. Let L choose the longer response by Python character count on unmodified strings and randomize equally on equal lengths. Let F keep strict scores and use L on score ties. Let C use one uniformly random order of a comparison. Compute its expectation exactly from both logged orders, with a flip costing half. Let T keep strict scores and use C on score ties.

For each judge separately, let k be the number of score ties among n prompts. The matched policy U draws exactly k prompts uniformly without replacement, uses C there and F elsewhere. Each prompt has inclusion probability k/n, so its expected choice is (k/n)C + (1−k/n)F. This is an expectation over the allocation, conditional on saved judgments. Recompute k in every resample. The two registered gains are disagreement of U minus T and of F minus T. Positive values favor T. Also report the risks of S, L, C, F, U and T, order flips, vote counts and tie counts.

Resample n prompts with replacement, keeping all models, votes, scores and presentations together. Use 20,000 draws from NumPy default_rng(2026122645).multinomial with uniform probabilities and prompt IDs sorted lexically. Report marginal percentile 95% intervals and simultaneous 95% intervals for the two gains × two comparison prompts × five summaries (panel and four models). For each draw take the maximum absolute deviation of these 20 gains from their respective observed values. Use the 95th percentile of those maxima as a common half-width around each observed gain, without studentization. No null tests. Intervals describe prompt variation conditional on these fixed votes and predictions. They omit new-rater, generation and model-population uncertainty.

## Data

Use the 87 fixed natural pairs in Experiment 31's manifest (SHA-256 64e64a8408e32b1538d302cc49adb7950a2bf48bad1e2da094a9c810b5170a3e). The higher correctness answer has rating 4 of 4 and the other 0 or 1. Match the original validation rows to NVIDIA preference records by exact prompt and unordered answer strings. Use all unprocessed votes. Positive strength favors response 2. Check the 86 matched prompts, orientation and counts against Experiment 38's check.json (SHA-256 f6ff91f27f577224a5dfa4a0e82401e7d62b173b9ea5c3922007e7066d236124). Keep all disputed labels. Use validation.jsonl.gz (SHA-256 610eeb5289494d613c4c0f70aade2df8df0b499f3a24e76d232f74e6909d010a) and preference.jsonl.gz (SHA-256 a5cd48600fb7a330cf0ccc8f59051e24e8f236907c379f42eff1ba18da55204b) from the release linked in the README.

The 86 prompts with direct preference votes form the primary analysis. Give full-87 point bounds on both gains by setting the missing prompt's p to 0 and 1, using the same value for all policies and judges and recalculating k/n for 87. Separately report point estimates with marginal intervals for all 87 under the published correctness ordering. Neither sensitivity drives the verdict. The sample was selected for a large correctness gap. We cannot establish rater independence, within-rater repeatability or independent answer generators.

## Baselines

U matches T in scoring and comparison calls. F uses no additional comparison. S and L separate the score and length baselines. C compares every pair. Report calls both from scratch and after scoring, for one order and for collecting both orders. Equal call counts need not imply equal tokens, latency or money.

## What would falsify it

Use only the ordinary comparison panel's two simultaneous intervals for the primary conclusion. Support requires both lower endpoints above zero. An upper endpoint below zero on either comparison contradicts the joint hypothesis. Otherwise call it inconclusive. Any claim that every model gains requires both lower endpoints above zero for each model. The structured comparison is secondary. Do not substitute it for the primary analysis.

## Models and harnesses

Use only the greedy vLLM judge models Gemma 3 27B, Llama 3.1 8B, Mistral 7B Instruct v0.3 and Qwen2.5 7B. For each model use Experiment 33 scores_*_33a_bs1_nat.csv, Experiment 32 choices_*_exp32_pw_vllm.csv for ordinary comparisons and Experiment 33 choices_*_33a_dcj_pw_nat.csv for structured comparisons. Verify both scores and both orders of both comparisons for every pair, including response orientation. Stop on unexpected missingness, duplicate records, inconsistent labels or ambiguous joins. Save input hashes. These judge prompts concern factual correctness and, for structured comparisons, instruction following. The human target is an overall preference.

## Cost estimate

Zero new inference, annotation or provider calls. Zero dollars. One local CPU process, under ten minutes.
