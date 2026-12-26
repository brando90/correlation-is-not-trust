# Matched comparisons and review (12-25-2026)
Created: 12-25-2026 20:25 CST
Last updated: 12-25-2026 20:48 CST

## Goal
Compare decisions using the same loss and matched examples.
## What ran
Local CPU replay, a single thread per study. Codex owns analysis, notification and review reconciliation. No additional charges. Four independent reviews requested via the mega QA runner on one revision. Subscription plans only. One eligible call per reviewer and recovery only after a documented access failure.
## Results
Positive matched reduction on 34 and 37 pairs (11 tasks). Six inconclusive checklist contrasts. See RESULTS.md for intervals.
## Stuck / blocked
Stanford Codex 85% weekly usage. No idle GPU on the designated node. Historical jobs separate from this replay.
## Next steps
[p 9/10] python3 experiments/34_matched_decision_loss_and_judge_selection_start_25Dec2026/scripts/analyze.py
## Brando to-do
None for replay.
## Log
12-25-2026 20:25 CST -- Registered the matched analysis before execution.
12-25-2026 20:48 CST -- Scores reconstructed and checks passed. Preparing independent review.
