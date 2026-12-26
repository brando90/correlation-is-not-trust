# Taking the lower score preserved rating accuracy under one of two rubrics (12-25-2026)

**Status:** DONE. **Last updated:** 12-25-2026 22:17 CST.

We combined GPT-6 Astra via Codex with Claude Opus 5.5 via Claude Code, then calibrated each combination separately. On items with five ratings, the minimum met the 0.02 RPS margin against both judges with the entailment rubric. Under the original rubric its difference from Opus was +0.00559 [−0.00468, +0.02278]. That interval crosses the limit. This is inconclusive about preservation under that rubric. Neither comparison establishes better decisions than the strongest single judge.

[Registration](PREREG.md) in a3786ab. The first input assertion stopped before fitting or reading model scores. The [amendment](https://github.com/brando90/correlation-is-not-trust/commit/0b9f48181a10aeae6ca22d7c9946615c253e316d) retained the five-rating rule and separately added all observed ratings. We verified all seven input digests against the committed files. The pinned human data stayed on skampere1. CPU only, no model calls or new charges.

| Phase | Status |
|---|---|
| Verify ratings, slots, rotations, candidate digests and task splits | DONE |
| Fit each method on 18 items from 6 tasks, evaluate on 27 items from 9 other tasks | DONE |
| Repeat with four or five ratings on 30 training and 45 evaluation items | DONE |

The following estimates use 10,000 paired bootstrap draws of held-out tasks. Intervals condition on the fitted calibrators. A lower ranked probability score (RPS) is better. The differences subtract the named single judge's loss. The continuous mean and maximum are descriptive. No tasks were missing after matching.

## One presentation with the original rubric

As of 12-26-2026, on the 75 training and evaluation items before filtering for five ratings, the minimum equals Astra on 71/75. This small difference limits what the test can reveal about combining judges.

Primary test with five ratings. Calibration used 90 ratings on 18 items from 6 tasks. Evaluation used 135 ratings on 27 items from 9 tasks.

| Score source | RPS [95% interval] | Difference vs Astra | Difference vs Opus |
|---|---|---|---|
| Astra | 0.13388 [0.09908, 0.17267] | — | 0.00623 [-0.00468, 0.02354] |
| Opus | 0.12766 [0.10158, 0.15548] | -0.00623 [-0.02354, 0.00468] | — |
| Min | 0.13324 [0.09891, 0.17144] | -0.00064 [-0.00191, 0.00000] | 0.00559 [-0.00468, 0.02278] |
| Mean | 0.12888 [0.09914, 0.16037] | -0.00500 [-0.01497, 0.00145] | 0.00123 [-0.00356, 0.00888] |
| Max | 0.12776 [0.10158, 0.15580] | -0.00612 [-0.02344, 0.00468] | 0.00011 [0.00000, 0.00032] |

Sensitivity with four or five ratings. Calibration used 138 ratings on 30 items from 10 tasks. Evaluation used 207 ratings on 45 items from 15 tasks.

| Score source | RPS [95% interval] | Difference vs Astra | Difference vs Opus |
|---|---|---|---|
| Astra | 0.13339 [0.11391, 0.15396] | — | 0.00098 [-0.00689, 0.00908] |
| Opus | 0.13241 [0.11190, 0.15298] | -0.00098 [-0.00908, 0.00689] | — |
| Min | 0.13244 [0.11203, 0.15359] | -0.00095 [-0.00312, 0.00106] | 0.00003 [-0.00722, 0.00816] |
| Mean | 0.13038 [0.11040, 0.15122] | -0.00301 [-0.00767, 0.00135] | -0.00203 [-0.00627, 0.00271] |
| Max | 0.13201 [0.11245, 0.15192] | -0.00138 [-0.00902, 0.00547] | -0.00040 [-0.00240, 0.00168] |

## Median of three presentations with the entailment rubric

Primary test with five ratings. Calibration used 90 ratings on 18 items from 6 tasks. Evaluation used 135 ratings on 27 items from 9 tasks.

| Score source | RPS [95% interval] | Difference vs Astra | Difference vs Opus |
|---|---|---|---|
| Astra | 0.13637 [0.10609, 0.16915] | — | 0.00149 [-0.00552, 0.00921] |
| Opus | 0.13488 [0.10471, 0.16820] | -0.00149 [-0.00921, 0.00552] | — |
| Min | 0.13738 [0.10511, 0.17229] | 0.00100 [-0.00446, 0.00707] | 0.00249 [-0.00180, 0.00694] |
| Mean | 0.13358 [0.10364, 0.16734] | -0.00279 [-0.00815, 0.00094] | -0.00130 [-0.00599, 0.00231] |
| Max | 0.13304 [0.10537, 0.16453] | -0.00334 [-0.00871, 0.00170] | -0.00185 [-0.00862, 0.00285] |

Sensitivity with four or five ratings. Calibration used 138 ratings on 30 items from 10 tasks. Evaluation used 207 ratings on 45 items from 15 tasks.

| Score source | RPS [95% interval] | Difference vs Astra | Difference vs Opus |
|---|---|---|---|
| Astra | 0.13752 [0.11786, 0.15826] | — | -0.00189 [-0.01096, 0.00980] |
| Opus | 0.13941 [0.11780, 0.16199] | 0.00189 [-0.00980, 0.01096] | — |
| Min | 0.13692 [0.11603, 0.15851] | -0.00060 [-0.00545, 0.00359] | -0.00249 [-0.00855, 0.00542] |
| Mean | 0.13423 [0.11386, 0.15593] | -0.00330 [-0.01176, 0.00317] | -0.00519 [-0.00894, -0.00110] |
| Max | 0.13618 [0.11671, 0.15702] | -0.00134 [-0.01079, 0.00517] | -0.00323 [-0.00686, 0.00060] |

The observed-count sensitivity meets the margin under both rubrics. It adds six held-out tasks and four training tasks, so we cannot attribute the difference solely to the number of raters per item. On the 45 original-rubric items, Astra RPS is 0.13339, reproducing the historical 0.1334. The primary analysis has only nine held-out task clusters.

[All metrics and input hashes](results/aggregate.json) include cross-entropy, total variation distance, Spearman and Pearson correlations, error in mean rating and every finite draw count. To reproduce on the authorized rating host, run `python3 scripts/lean_ensemble.py --out /tmp/lean_ratings_aggregate.json` from this directory. Synthetic checks in `scripts/test_lean_ensemble.py` require no private data. The private labels prevent full public replay.

**TLDR-end:** [correlation-is-not-trust: matched Lean ensembles] The minimum met the margin with the entailment rubric. Preservation with the original rubric remains inconclusive.
