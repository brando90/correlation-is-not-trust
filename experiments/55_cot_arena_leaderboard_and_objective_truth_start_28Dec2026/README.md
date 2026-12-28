# Experiment 55 — Production Chain-of-Thought (CoT) Judging on Chatbot Arena 140k & Objective Verifiable RewardBench (12-28-2026)

Date: 2026-12-28  
As of 2026-12-28  
Tests whether production Chain-of-Thought (CoT) judging (`max_tokens=512`, step-by-step reasoning + `Final verdict: A/B`) eliminates or retains Chatbot Arena Bradley-Terry Elo drift and RewardBench objective label-exchange switching on flagship `Gemma-3-27B` (full `N=1,000` Arena + `611` RewardBench = `8,055` calls) and frontier `gpt-6-astra` (`Codex CLI --effort low`, pre-run amendment at `8b4b1c7` after `claude-opus-5-5` 5-hour quota limit at `0/1,300`; `N=160` Arena + `100` RewardBench = `1,300` unique calls, plus a quota-halted `373/800` partial `claude-opus-5-5` Arena diagnostic).

- Preregistration: [PREREG.md](PREREG.md)
- Results: [RESULTS.md](RESULTS.md)
- Scripts: `scripts/run_exp55_vllm.py`, `scripts/run_exp55_frontier.py`, `scripts/analyze_exp55.py`, `scripts/crosscheck_exp55.py`
