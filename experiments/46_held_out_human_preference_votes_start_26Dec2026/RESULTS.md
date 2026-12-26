# Predicting individual human preferences from other judgments (12-26-2026)

**Interpretation corrected after review (12-26-2026).** This is a comparison within a linked annotation task. [Annotators rated both answers and then chose between them](https://arxiv.org/html/2410.01257v2#S2). [Strong disagreement could change panel size](https://arxiv.org/html/2406.08673v1#S2.SS1). Only the direct comparator excludes the target vote. The target voter may contribute to the predictor based on ratings. [Experiment 51](../51_rater_removal_bounds_start_26Dec2026/RESULTS.md) finds that removing a possible contributor can reverse the difference. Do not treat the following comparison as independent prediction of a new voter.

The [preregistered hypothesis](PREREG.md) ([commit f89e297](https://github.com/brando90/correlation-is-not-trust/commit/f89e297)) was **refuted**. Across 8,206 prompts with 27,701 human preference votes, choosing the response with the higher published helpfulness rating made **3.17 percentage points fewer errors** than taking the majority of the other direct votes (95% paired interval 2.74 to 3.61 points). The advantage came from pairs with distinct ratings. When the ratings tied, the majority's advantage over a coin flip was uncertain.

**Post hoc boundary.** [Repeating the comparison without the prior exposure exclusion](SENSITIVITY.md) preserved the pooled direction on 9,039 prompts (−2.53 points [−2.95, −2.12]). The primary panel favored ratings on 6,893 prompts with odd vote counts (−4.10 [−4.53, −3.66]) and favored the remaining voters on 1,313 with even counts (+1.73 [+0.25, +3.24]).

## Human comparators

NVIDIA HelpSteer2 and HelpSteer2-Preference supply all ratings and votes. Python and NumPy perform the comparison. No model scored these items. Each raw vote takes one turn as the target. For the direct comparator, remove that vote and count how many remaining voters favor each response. Disregard the magnitude of their preference. Equal counts receive half an error. The ratings rule uses the higher published 0–4 helpfulness score, breaking ties randomly. The length rule changes only tied decisions, favoring the longer response in characters and randomizing equal lengths.

The table reports percent error and 95% intervals. Differences are percentage points calculated before rounding. A negative value favors the first rule. Each prompt carries equal weight regardless of vote count.

| Prompts | Pairs | Votes | Ratings | Other votes | Ratings minus others | Length on ties |
|---|---:|---:|---|---|---|---|
| All | 8,206 | 27,701 | 21.27 [20.77, 21.76] | 24.43 [23.75, 25.13] | −3.17 [−3.61, −2.74] | 19.93 [19.37, 20.50] |
| Train | 7,889 | 26,650 | 21.14 [20.63, 21.64] | 24.25 [23.56, 24.96] | −3.11 [−3.56, −2.68] | 19.75 [19.18, 20.32] |
| Validation | 317 | 1,051 | 24.46 [21.83, 27.04] | 28.96 [25.32, 32.68] | −4.50 [−6.95, −2.05] | 24.46 [21.31, 27.56] |
| Distinct ratings | 5,945 | 20,251 | 10.34 [9.91, 10.79] | 15.16 [14.48, 15.84] | −4.82 [−5.16, −4.49] | 10.34 [9.91, 10.79] |
| Equal ratings | 2,261 | 7,450 | 50.00 [50.00, 50.00] | 48.82 [47.54, 50.11] | +1.18 [−0.11, +2.46] | 45.16 [43.99, 46.32] |
| Both rated 4 | 1,417 | 4,825 | 50.00 [50.00, 50.00] | 46.34 [44.66, 47.99] | +3.66 [+2.01, +5.34] | 44.52 [42.99, 46.06] |
| Equal ratings below 4 | 844 | 2,625 | 50.00 [50.00, 50.00] | 52.97 [50.82, 54.98] | −2.97 [−4.98, −0.82] | 46.22 [44.42, 48.05] |
| Both below 4 | 1,800 | 5,823 | 29.08 [27.98, 30.21] | 32.64 [31.04, 34.28] | −3.56 [−4.67, −2.45] | 27.31 [25.95, 28.65] |

- **Contribution to the overall difference.** Distinct ratings contributed −3.49 points [−3.74, −3.25] and ties contributed +0.33 [−0.04, +0.68]. These contributions use all 8,206 prompts as denominator. Tied ratings accounted for 27.55% [26.57, 28.50] of prompts, including 17.27% [16.45, 18.08] tied at the ceiling. Both ratings were below 4 on 21.94% [21.03, 22.84] of prompts.
- **Ties and length.** Choosing the longer answer on ties reduced overall error by 1.33 points [1.01, 1.67] versus random tie breaking and 4.50 [4.00, 4.99] versus the other-vote majority. On validation alone the difference versus random tie breaking was 0.00 [−1.74, +1.78]. Randomizing every choice gives 50% expected error by definition. The association with length cannot establish that making a response longer improves its quality.
- **Budget of the direct comparator.** Of 8,206 prompts, 594 had two votes, 5,433 had three, 700 had four, 1,460 had five and 19 had six. The comparator often had only two votes after holding one out. The remaining votes tied in 18.88% [18.24, 19.52] of decisions after equal weighting by prompt. A disagreement within a pair of voters guarantees a wrong prediction by the other voter. This design does not estimate the performance of a larger independent panel.

## Sample and uncertainty

Starting with 9,125 published preference rows, we excluded one with fewer than two votes, two with empty or identical normalized inputs, 861 with prior exposures and 55 further duplicates, in that order. All remaining responses matched the source split and had unambiguous helpfulness ratings. The exposure set included 863 normalized prompts and 1,731 responses from Experiments 27, 31, 37, 43 and 44. Zero raw votes were indifferent. All 1,961 retained prompts with aggregate preference zero remained eligible. The published aggregate preference played no role in the decision rules.

The primary interval used 10,000 paired prompt bootstrap draws, resampling the original number of prompts within each source split, seed 2026122646. The protocol's zero margin tests direction. No p-value was specified. Subgroups use the same design within their respective populations. Their intervals are descriptive without multiplicity adjustment.

Earlier exclusions depended in part on human judgments. The remaining sample is conditional on that selection, published data availability and the minimum vote count. We lack rater identities and matched annotation budgets. Holding out a direct vote keeps that vote out of the direct comparator. We cannot tell whether the same person contributed to either aggregate rating or to other prompts. Prompt resampling preserves overlapping votes within each question but cannot measure dependence across prompts due to shared raters or uncertainty from recollecting the ratings. The target is agreement with a person's preference, with no independent correctness label. These data establish neither within-person inconsistency nor a general ceiling for human or model judges.

## Reproduction

[Vote counts and scores per prompt](results/panel.csv) · [Source hashes and exclusions](results/source.json) · [All paired estimates and intervals](results/summary.json) · [Analysis](scripts/humans46.py) · [Tests](scripts/test_humans46.py)

Run `python3 scripts/humans46.py --replay` from this folder to reproduce all numerical comparisons from the compact panel. With the pinned public data available as described in [README.md](README.md), omit `--replay` for full reconstruction. Six tests passed, including explicit removal of each vote, independent sampling and checks against the pinned files. The numerical replay reproduced the summary byte for byte on this host. Additional spend was $0.

## Why the other-vote rule struggles (12-26-2026)

For a prompt with m majority votes and l minority votes, the mean leave-one-out error is one for even splits. It is (l + m/2)/(m + l) when the difference is one, and l/(m + l) for larger differences. This follows by taking a turn removing each majority vote and each minority vote, counting a tied prediction as half an error. In particular, when two people disagree, each remaining voter predicts the other incorrectly.

The 180 even splits contributed −1.10 points to ratings minus other votes, the 2,391 margins of one contributed −6.28 and the remaining 5,635 contributed +4.21, with small rounding differences. These contributions describe the retained sample. The 52.97% error among lower rating ties pools all sizes. For the 606 three-vote cases it was 54.57%. Restoring previous exposures does not undo filtering in the source.

[Count replay](scripts/selection46.py) · [Results](results/selection46.json). A simple model of identically distributed independent votes at fixed panel size fits these counts poorly. Selection on disagreement or heterogeneous probabilities could also produce unusual counts. Vote frequencies alone cannot prove that a particular person's rating was retained.
