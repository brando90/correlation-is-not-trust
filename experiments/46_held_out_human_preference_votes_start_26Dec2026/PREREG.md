# Experiment 46. Held-out human preference votes (12-26-2026)

As of 12-26-2026, before computing outcomes on the remaining prompts. This is a new analysis of archived data. The panel design and prior studies are known. The original ratings and votes predate the protocol.

## Hypothesis

A majority of the other direct preference votes predicts a held-out vote with lower mean error than ranking the two responses by their published aggregate helpfulness ratings.

## Properties and metrics

Hold out each raw numerical vote in turn. Positive strength favors response 2 and negative strength favors response 1. Zero is indifference. Give error 0 for agreeing with a directional vote, 1 for opposing it and 0.5 for a random choice or a held-out indifferent vote (including two ties). A rule that always randomizes has error 0.5. Use expected errors without simulating tie breaks.

Take the mean over held-out votes within a prompt, then average equally across prompts. The primary contrast is helpfulness error minus other-vote majority error. Report prompt and vote counts, counts of indifferent votes, prompt shares with tied ratings, tied ceiling ratings (4 and 4) and no ceiling (both ratings below 4), plus the prompt-weighted rate of tied majorities.

Report the contrast and both losses on all prompts, each source split, strict ratings only, tied ratings only, ceiling ties, ties below ceiling and both ratings below 4. Decompose the pooled contrast into the unconditional contributions of ties and strict ratings, each computed by setting the other prompts' differences to zero. For a subset without prompts return unavailable. These are secondary descriptions.

Use paired 95% percentile intervals for errors, differences, contributions and shares. Sample prompts with replacement separately within the train and validation strata with their observed sizes. Reuse each prompt's entire vote block for all methods. Use 10,000 draws with NumPy default_rng(2026122646), train before validation. For subgroup intervals resample inside each subgroup and stratum holding their sizes fixed. No multiplicity adjustment or secondary significance tests.

## Data

Take all eligible rows in [NVIDIA HelpSteer2 and HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a) using the three compressed file digests from [Experiment 37](../37_fresh_human_preferences_start_25Dec2026/results/manifest.json). Use both train and validation. Join both responses exactly on source split, prompt and response text to the published 0–4 helpfulness ratings. Reject conflicting duplicate ratings. Require nonempty prompt and two distinct nonempty responses after Unicode NFKC normalization, case folding and whitespace collapse. Require at least two entries in all_preferences_unprocessed. Validate every vote as an integer in −3 through 3. Stop on malformed votes.

Exclude every normalized prompt and response exposed by Experiments 27, 31, 37, 43 and 44. This includes both original responses to the prompts from 27 and 31, every development and test item in 37, all 48 items in 43 and the next 264 training items in 44 (zero-based eligible positions 272 through 535 from the extended 37 freeze). Check the earlier panel hashes. Among the remaining candidates sort globally by SHA-256 of `20261226-exp46-` followed by the normalized prompt, breaking ties by the zero-based preference row number. Keep the first eligible occurrence of each normalized prompt and response. Do not filter by aggregate preference, individual vote direction, helpfulness gap, ceiling or text length. Retain indifferent votes and every aggregate tie if present. Report exclusion counts. The sample size is determined by these rules.

## Baselines

- Rank by sign of helpfulness for response 2 minus response 1, randomizing equal scores.
- For each held-out vote count only other directional votes for each side. Favor the higher count and randomize equal counts. Ignore magnitude. Never use the aggregate preference or a curated vote subset as a predictor.
- Retain strict helpfulness choices and favor the longer response in characters on ties, randomizing equally long ties. Report its error and difference from each main rule. Also report always-random error.

## What would falsify it

The hypothesis is supported if the pooled interval lies strictly above zero and refuted if it lies strictly below zero. Otherwise it is inconclusive. The zero margin tests direction only. Report effect size without implying a practical threshold.

## Models and harnesses

Python and NumPy compute the comparison from numerical human judgments. No solver, judge model, language model call or new annotation. The sample is conditional on source availability, the minimum vote count, and earlier exclusions selected in part by labels. It cannot identify within-person inconsistency, correctness, a universal human ceiling or a causal advantage of an interface. The direct comparator uses same-task labels and may have a different annotation budget. Individual raters may overlap across questions or annotation types. Holding out one vote cannot decontaminate an existing aggregate helpfulness rating. Prompt intervals retain within-prompt dependence but omit cross-prompt rater dependence, uncertainty of the published ratings and uncertainty about selection.

## Cost estimate

Zero dollars, no provider requests. One bounded local CPU analysis of existing files, with batched resampling.
