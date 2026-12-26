# The anonymous ratings permit opposite conclusions (12-26-2026)

**The registered robustness claim failed.** Under the common-rater assumption, removing a voter's own ratings can put the remaining ratings ahead of the other votes by 12.65 points or behind by 3.83 points. Both endpoints are attainable from the same released lists. We cannot tell which rule would predict a new rater better.

## What is observed

The [preference study](https://arxiv.org/html/2410.01257v2#S2) collected ratings before preferences within a task. The [rating study](https://arxiv.org/html/2406.08673v1#S2.SS1) describes recruiting additional annotators after strong disagreement. This makes independence implausible. The public files supply no shared individual identifiers that would tell us which ratings to remove for a particular vote. Equal counts do not prove a shared panel.

Of 8,206 primary prompts in [Experiment 46](../46_held_out_human_preference_votes_start_26Dec2026/RESULTS.md), **7,523 had equal list sizes**, with 25,501 directional votes. We excluded 683 unequal counts and lost none to missing or conflicting records. The matched prompts comprise 7,233 training and 290 validation rows. There were 388, 5,305, 359, 1,452 and 19 prompts with 2, 3, 4, 5 and 6 votes, respectively. We kept the six-vote rows despite the collection paper describing a target of three to five annotators. The release does not verify the number of distinct people.

## Matched results

Python, NumPy and SciPy replay of NVIDIA HelpSteer2 and HelpSteer2-Preference. No judge LLM or new annotations. Prompt-weighted percentages with marginal 95% percentile intervals. The last column gives paired percentage-point differences. A negative difference favors ratings.

| Decision rule | Error | Error minus other votes |
|---|---:|---:|
| Remaining-vote majority | 24.51 [23.80, 25.22] | Reference |
| Published ratings, possible overlap | 21.09 [20.57, 21.61] | −3.42 [−3.86, −2.99] |
| Full unrounded means, possible overlap | 18.08 [17.58, 18.58] | −6.43 [−6.81, −6.05] |
| After removal, most favorable matching | 11.86 [11.51, 12.22] | −12.65 [−13.25, −12.05] |
| After removal, least favorable matching | 28.34 [27.60, 29.08] | +3.83 [+3.46, +4.21] |

The [protocol](PREREG.md) required improvement under every matching. The worst difference has a strictly positive lower endpoint, contradicting that prediction. Its positive sign does not establish that majority voting wins under the real matching. The 95% outer interval from the lower percentile of the best endpoint to the upper percentile of the worst was [−13.25, +4.21] points. All 20,000 draws resample entire prompts within split and keep each prompt's alternatives together. They do not model dependence among different prompts rated by the same person.

Restoring previous exposures gave 8,202 matched prompts out of 9,039, with 27,911 votes. The descriptive range was −12.10 to +3.84 points, outer interval [−12.66, +4.20]. The source filtering remains.

## Why the ambiguity is real

Consider ratings 0, 1 and 2 on each answer. Three people prefer answers 1, 2 and 2, in that order. The table gives two possible ways of assigning them the very same scores.

| Person | Preference | Matching A, ratings for answers 1 and 2 | Matching B, ratings for answers 1 and 2 |
|---|---:|---:|---:|
| 1 | 1 | (0, 2) | (2, 0) |
| 2 | 2 | (1, 0) | (0, 1) |
| 3 | 2 | (2, 1) | (1, 2) |

On removing each person's two ratings, the remaining means predict every preference correctly under A and every preference incorrectly under B. The remaining-vote majority incurs two errors in either case.

We fix the first list and enumerate which positions correspond to voters for answer one. For each possibility, solve two assignment problems over the second list. An edge's cost is the error after removing that pair of ratings, with half an error for a tie. Permuting voters with the same preference has no effect. Each assignment uses each rating once and realizes an admissible matching. The bounds are sharp if different prompts can have unrelated matchings. They apply to arithmetic means under this assumption. No attempt was made to infer individual identities.

[Analysis](scripts/analyze51.py) · [Numeric inputs](results/ratings51.csv) · [Estimates](results/summary51.json) · [Independent enumeration tests](scripts/test_analyze51.py). An independent check enumerated both sides' permutations on every matched pattern and reproduced all 18 sets of estimates and interval endpoints to 1e−12.
