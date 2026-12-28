# Experiment 55 — Production Chain-of-Thought (CoT) Judging on Chatbot Arena 140k & Objective Verifiable RewardBench (12-28-2026)

Date: 2026-12-28  
As of 2026-12-28  
Tests whether production Chain-of-Thought (CoT) judging (`max_tokens=512`, step-by-step reasoning + `Final verdict: A/B`) eliminates or retains Chatbot Arena Bradley-Terry Elo drift and RewardBench objective label-exchange switching on flagship `Gemma-3-27B` (full `N=1,000` Arena + `611` RewardBench = `8,055` calls) and frontier `claude-opus-5-5` (`N=160` Arena + `100` RewardBench = `1,300` calls).

- Preregistration: [PREREG.md](PREREG.md)
- Results: [RESULTS.md](RESULTS.md)
- Scripts: `scripts/run_exp55_vllm.py`, `scripts/run_exp55_frontier.py`, `scripts/analyze_exp55.py`, `scripts/crosscheck_exp55.py`
