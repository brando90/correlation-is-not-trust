# Fresh decisions (12-25-2026)
Created: 12-25-2026 21:42 CST
Last updated: 12-25-2026 23:35 CST

## Goal
Test fresh human preferences and held-out judge selection without a supplied answer. Existing pairs have already informed the policy.
## What ran
Owner and notifier Codex. Both models complete. Local Ollama Apple GPU estimate 7–10 GiB for 20–90 minutes. Apple CPU scorer estimate 3–5 GiB for up to one hour. Single worker per model. No charges. Cap 2,112 Ollama attempts and 528 reward scores.
## Results
264 eligible pairs sampled, 64 development and 200 held out.
## Stuck / blocked
Shared Claude protection hold excludes that reviewer. Older pinned GPU studies are separate.
## Next steps
Collection is closed. Experiment 42 records a separate label intervention.
## Brando to-do
None for this run.
## Log
12-25-2026 21:42 CST -- Manifest prepared before scoring.
12-25-2026 21:44 CST -- be8c324 verified on origin/main. cint37-local on the Apple GPU, 5.0 GB reported by Ollama, 8,192 context, model digest matched. Local model calls only.
12-25-2026 21:47 CST -- CPU loading restarted without outcome access. Transformers 4.57.2 attempted attribute access on a JSON dict. Direct DebertaV2TokenizerFast uses the same files. No model, label, budget or method changes. Off-repository logs in /tmp/cint-fresh.gkSBp9, one writer per score file.
12-25-2026 22:04 CST -- 80 Ollama journal entries and 348 CPU scores. The first 75 calls took about 19 minutes, longer than planned. Prospective contingency recorded before outcome access.
12-25-2026 22:21 CST -- CPU arm complete 528/528, exit 0. Qwen 137/1056 entries. Neither journal has been opened for outcome analysis.
12-25-2026 22:41 CST -- 375 of 1,056 Ollama cells complete, zero failed attempts. All eight host-dependent reproduction tests passed on skampere1.
12-25-2026 23:07 CST -- 670/1056 valid scores and preferences with no failed attempts. Original time window still active. Predictions remain unopened.
12-25-2026 23:32 CST -- 1,056/1,056 Qwen, no retries. Both arms exited 0. Paired difference −14 points [−18.25, −9.75].
12-25-2026 23:34 CST -- Experiment 39 reselected in 2,000 samples. Direct loss minus Spearman paired interval [0, 20.25] points.
