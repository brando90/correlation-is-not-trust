# Qwen choice controls (12-26-2026)

Created and updated 12-26-2026 00:10 CST. Codex owns the local journal and notification. Use the same Mac as 37 and 42 to retain the model digest and runtime. One local Apple GPU, 5 GB observed, intermittent prompt processing, 30–60 minutes expected. Limit of two hours, 528 requests with at most 1 retry each. No external inference. Protocol and manifest frozen before inference.

12-26-2026 00:14 CST. Commit 267cbc3 verified on main before launch at 00:10 CST. The first attempt timed out loading the weights. The registered retry succeeded. Local digest verified and Ollama reports 5.0 GB on GPU with context 8192. No outcomes inspected.

12-26-2026 01:26 CST. Complete at 01:26:04 CST, exit 0. All 528 requests produced a valid response, including two successful retries. The wall-time contingency was unused. Journal SHA-256 89237df3e4cddf3ffde8c5a5c5da4e57d51392d12a0e11be99405c9dc66b1a3b. At 01:28 Ollama reported no allocated model. No active job or remaining action on this host.
