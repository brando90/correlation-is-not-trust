# Matched comparisons and review (12-25-2026)
Created: 12-25-2026 20:25 CST
Last updated: 12-25-2026 21:33 CST

## Goal
Compare decisions using the same loss and matched examples.
## What ran
Local CPU replay, a single thread per study. Codex owns analysis, notification and review reconciliation. No additional charges. Four independent reviews requested via the mega QA runner on one revision. Subscription plans only. One eligible call per reviewer and recovery only after a documented access failure.
## Results
Positive matched reduction on 34 and 37 pairs (11 tasks). Six inconclusive checklist contrasts. See RESULTS.md for intervals.
## Stuck / blocked
Stanford Codex 85% weekly usage. No idle GPU on the designated node. Historical jobs separate from this replay.
## Next steps
[p 8/10] See ../../NEXT.md for the task-disjoint comparison and missing coverage.
## Brando to-do
None for replay.
## Log
12-25-2026 20:25 CST -- Registered the matched analysis before execution.
12-25-2026 20:48 CST -- Scores reconstructed and checks passed. Preparing independent review.
12-25-2026 21:19 CST -- Verified offline replay. Three reviews on ec2beab, two opposed landing. Cursor/Grok quota blocked. Added counterexamples and corrected scope. See RESULTS.md.
12-25-2026 21:33 CST -- Fourth review obtained via Cursor after refresh. Same source and prompt as the other three. Three opposed landing the reviewed version. See the review record and Experiment 36.
