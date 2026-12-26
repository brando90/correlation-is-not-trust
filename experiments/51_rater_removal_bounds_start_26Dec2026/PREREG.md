# Experiment 51. Can we remove a voter from the ratings? (12-26-2026)

As of 12-26-2026. We know Experiment 46 and its review. Its comparison may include a target voter's own helpfulness ratings. We have inspected schemas and counts of available ratings, without examining any results of this sensitivity analysis. This is a new analysis of old annotations.

## Hypothesis and failure criterion

Conditional on the same people supplying a pair's two rating lists and its preference votes, we hypothesize that the remaining mean ratings predict an omitted person's vote better than the majority of the remaining votes, regardless of how the three anonymized lists align. Use the matched subset below. Define the difference as error of remaining ratings minus error of remaining votes.

Support this if the upper confidence limit of the worst possible difference is strictly below zero. Contradict it if the lower confidence limit of the worst possible difference is strictly above zero. In the latter case there is a compatible alignment that defeats the claim. Separately report whether even the most favorable alignment has a strictly positive lower confidence limit. Otherwise report any unidentified sign. Do not infer actual overlap, the true alignment, or performance on independent people.

## Source and inclusion

Use the Experiment 46 primary 8,206-prompt panel (e48e1fc7c330f8ce7e661abe959cc19617c82869dc4f72dc12e52d12511f5a39). A descriptive sensitivity uses its 9,039-prompt inclusive panel. Both are derived from the same pinned NVIDIA HelpSteer2 release. Match the preference row by its original index and join both sides to disagreements.jsonl.gz (SHA-256 53435e0e2926620bf08ce91f278d7368ee6903f416a47764fe8839f3b71b3ab4) by split, exact prompt and response. Require unique rating multisets per answer, both of size n, equal to the number of directional votes, n at least two. Report missing, conflicting and mismatched cases. Keep all ties and all rating levels. Do not assume list order identifies a person.

## Estimand and uncertainty

For each possible pair of bijections assigning each side's n ratings to the same n indexed votes, remove each target's two ratings and its vote. Predict by comparing the two remaining arithmetic means and separately by the sign of the remaining vote majority. A tie costs half an error. Average over all targets within prompt before minimizing and maximizing over the two bijections. Average bounds over prompts equally. This allows a separate arbitrary assignment per prompt and makes no claim about matching across prompts. Report the original aggregate comparison and the full unrounded means on exactly this subset, along with the two error bounds. Verify extrema against brute force for small synthetic examples.

Resample prompts with replacement within source split 20,000 times via NumPy default_rng(2026122653). Report a marginal 95% percentile interval for the worst endpoint and an outer interval taking the 2.5th percentile of the best and 97.5th of the worst. Other intervals are descriptive. Show limits from selection, unequal panel sizes and filtering. Removing an unknown matched rating is a hypothetical calculation. An average of raw ratings differs from the dataset's published aggregate.

## Cost

No judge LLM or inference service. CPU replay of published annotations only, zero new ratings and no charges. Keep text and any identities off Git.
