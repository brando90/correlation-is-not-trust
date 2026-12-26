# Prior exposure and number of voters (12-26-2026)

As of 12-26-2026. **Post hoc.** After observing lower held-out error for published ratings than for the other human votes, we asked whether earlier selection on labels accounted for the direction. Rebuild the eligible pool from scratch without the prior exposure filter, leaving all other rules and the sorting order intact. Repeat the overall comparison and stratify each panel by total number of raw votes and by parity. Retain ties. These panels overlap and cannot serve as independent replications.

## Prior exposure

Without any exposure exclusion, the direction persisted. After removing one record with too few votes, two empty or identical records and 83 duplicates from 9,125 rows, the expanded panel retained 9,039 prompts with 30,545 votes, including 1,989 aggregate preference ties. All 8,206 primary prompts remained, alongside 833 others. The ratings rule made 20.83% errors [20.36, 21.31] and the other-vote majority made 23.36% [22.73, 24.00]. The difference was −2.53 percentage points [−2.95, −2.12]. Earlier exclusions are thus unnecessary for this pooled direction. Original dataset selection still matters.

## Number of votes before holding one out

For both panels, the majority had lower error when the original number of votes was even. The ratings rule had lower error when it was odd. For the primary panel, 6,893 of 8,206 prompts had an odd number of votes. No individual vote was indifferent, so the remaining majority can tie only if the original number of votes was odd. Voting budgets and prompt populations differ across groups. The data cannot distinguish a tie mechanism from the effects of differences between prompts, raters or annotation procedures. In particular, with two original votes there is just one remaining voter, and the pattern at four votes differs.

Each table shows prompt-weighted error percentages, the paired difference in percentage points and the prompt-weighted percentage of remaining majorities tied. Negative differences favor ratings. We held the source-stratum sizes fixed within each group, resampled prompts with replacement in 10,000 paired draws (seed 2026122646) and took 95% percentile intervals. Groups overlap. These are descriptive intervals without multiplicity adjustment. The six-vote groups are too small for a precise comparison.

### Primary panel

| Raw votes per pair | Prompts | Votes | Ratings | Others | Ratings minus others | Tied majority |
|---|---:|---:|---|---|---|---|
| 2 | 594 | 1,188 | 20.96 [18.94, 22.98] | 14.98 [12.12, 17.85] | 5.98 [3.45, 8.59] | 0.00 [0.00, 0.00] |
| 3 | 5,433 | 16,299 | 18.04 [17.45, 18.68] | 21.08 [20.28, 21.92] | -3.04 [-3.52, -2.55] | 21.08 [20.28, 21.92] |
| 4 | 700 | 2,800 | 23.54 [22.07, 25.04] | 25.43 [23.21, 27.68] | -1.89 [-3.54, -0.29] | 0.00 [0.00, 0.00] |
| 5 | 1,460 | 7,300 | 32.17 [31.23, 33.10] | 40.21 [38.76, 41.68] | -8.04 [-8.96, -7.13] | 27.66 [26.14, 29.18] |
| 6 | 19 | 114 | 31.58 [21.93, 40.35] | 28.95 [18.42, 42.11] | 2.63 [-7.89, 12.28] | 0.00 [0.00, 0.00] |
| odd | 6,893 | 23,599 | 21.03 [20.50, 21.59] | 25.13 [24.40, 25.87] | -4.10 [-4.53, -3.66] | 22.47 [21.75, 23.20] |
| even | 1,313 | 4,102 | 22.49 [21.26, 23.74] | 20.75 [18.96, 22.62] | 1.73 [0.25, 3.24] | 0.00 [0.00, 0.00] |

### Expanded panel

| Raw votes per pair | Prompts | Votes | Ratings | Others | Ratings minus others | Tied majority |
|---|---:|---:|---|---|---|---|
| 2 | 706 | 1,412 | 20.96 [19.05, 22.80] | 12.75 [10.34, 15.30] | 8.22 [5.88, 10.55] | 0.00 [0.00, 0.00] |
| 3 | 5,878 | 17,634 | 17.24 [16.64, 17.82] | 19.76 [18.99, 20.54] | -2.52 [-2.98, -2.04] | 19.76 [18.99, 20.54] |
| 4 | 797 | 3,188 | 23.59 [22.18, 25.00] | 24.34 [22.30, 26.41] | -0.75 [-2.26, 0.75] | 0.00 [0.00, 0.00] |
| 5 | 1,637 | 8,185 | 32.22 [31.34, 33.11] | 40.38 [38.99, 41.76] | -8.17 [-9.02, -7.29] | 27.75 [26.24, 29.21] |
| 6 | 21 | 126 | 30.95 [22.22, 39.68] | 26.19 [15.87, 38.89] | 4.76 [-5.56, 14.29] | 0.00 [0.00, 0.00] |
| odd | 7,515 | 25,819 | 20.50 [19.98, 21.02] | 24.25 [23.56, 24.96] | -3.75 [-4.16, -3.34] | 21.50 [20.81, 22.19] |
| even | 1,524 | 4,726 | 22.47 [21.30, 23.63] | 19.00 [17.39, 20.63] | 3.48 [2.13, 4.88] | 0.00 [0.00, 0.00] |

Run `python3 scripts/sensitivity46.py --replay` to regenerate [all sensitivity estimates](results/sensitivity.json) from the [expanded panel](results/inclusive_panel.csv) and [primary panel](results/panel.csv). The [source record](results/inclusive_source.json) gives file hashes and sample accounting. With `HS2_DIR` set, omit `--replay` for reconstruction from original public files. The tests independently remove each vote, reconstruct both panels and verify the expanded and subgroup contrast intervals by directly resampling prompt differences.
