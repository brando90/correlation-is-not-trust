# Human rating accuracy of ensembles on Lean (12-25-2026)

As of 12-25-2026. Retrospective extension of Experiment 28A. The behavioral results and some single-model scores are already known. No new evaluation sample. Freeze this analysis before fitting the ensembles.

## Hypothesis and falsifier

Combining judge scores by taking the minimum preserves ranked probability score (RPS) within the original 0.02 tolerance relative to either single judge, separately for two rubric conditions. For each condition require both upper paired 95% endpoints for minimum minus single to be below 0.02 to support preservation. A lower endpoint above 0.02 contradicts it. Otherwise report inconclusive. Report both conditions. This cannot demonstrate dominance on decision risk. Comparisons against the average and maximum are descriptive.

## Inputs and methods

Take GPT-6 Astra via Codex and Claude Opus 5.5 via Claude Code from the committed Experiment 10 H1_SINGLE and Experiment 14 ENTAIL_MED3 tables. No model calls. Use CRIT_TR for calibration and CRIT_R1 for held-out assessment, matching item and task within each condition before fitting or comparing any method. For ENTAIL_MED3 form each judge's median across three rotations, using the floor of the two-score average when two are present and excluding fewer than two. Use only the five-rater items from the pinned Experiment 14 file (SHA-256 ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c). Verify task separation. Give matched counts. No private text, identifiers or item-level human ratings leave the host.

For each single model and the minimum, continuous mean and maximum of the two scores, divide by five and fit the Experiment 07 ordinal cross-entropy calibrator separately on matched training data. Evaluate all fits on matched validation plus test tasks. Report mean RPS, cross-entropy in nats, total variation distance, Spearman and Pearson correlations of calibrated expectation with the average rating and paired RPS differences versus each single judge. Resample held-out tasks with replacement 10,000 times with seed 2026122540. Use the same tasks for all modes within a condition. Report marginal percentile intervals conditional on the fitted calibrators. Count undefined correlations and exclude them from correlation intervals. Do not pool conditions or declare a new validation of the behavioral scores.

## Cost

One CPU process on skampere1 with no GPU, no new predictions or charges. Bound each execution to 15 minutes. Restrict writes to a private scratch directory on the local temporary volume. Export only aggregate results.

## Amendment before fitting (12-25-2026 22:15 CST)

The first input check stopped before reading any model CSV or fitting a calibrator. The historical variable all5_ratings includes 45 items with five responses and 30 with four. The original five-rating eligibility rule stands. Apply it to the 18 training and 27 held-out items with five ratings before intersecting model coverage. Report a second, clearly separate sensitivity analysis using all 30 training and 45 held-out items with four or five responses before matching, as in Experiment 07. Use the original per-item losses and training procedure with the observed counts. No imputation. Report the actual number of ratings and task clusters after matching.
