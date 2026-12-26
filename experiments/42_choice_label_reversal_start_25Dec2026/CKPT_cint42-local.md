# Label order follow-up (12-25-2026)

Created 12-25-2026 23:34 CST. Last updated 12-25-2026 23:57 CST.

## Goal
Distinguish the preferred response field from its position on all 200 test prompts. The primary experiment ended before the follow-up was registered.
## What ran
Owner and notifier Codex. Registered 3518ce8. Same Apple GPU and local Qwen3.5 9B. About 5 GB and 25–70 minutes estimated. Two-hour cap, 400 IDs, at most two attempts each, no other model calls. Same Ollama 0.40.8 digest and options as 37. No extra charges.
## Results
400/400 valid, zero retries. B selected 292 times even in first position.
## Stuck / blocked
None.
## Next steps
Terminal status 0 and all request hashes verified. Numeric records live in the same private run directory as Experiment 37, under qwen42.jsonl. One writer only, no resume after a terminal stop.
## Brando to-do
None.
## Log
12-25-2026 23:34 CST -- Registered and launched on the local Apple GPU, supervision active. Ollama reported 5.0 GB, 100% GPU, 8,192 context.
12-25-2026 23:56 CST -- Journal closed. Both orders mapped to original answer positions. All 31 targeted tests passed.
