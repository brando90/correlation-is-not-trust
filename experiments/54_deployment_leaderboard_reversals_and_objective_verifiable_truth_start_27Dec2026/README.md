# Experiment 54: Deployment Leaderboard Ranking Reversals (Chatbot Arena 140k) & Objective Verifiable Ground Truth (RewardBench) (date: 2026-12-27)

Date: 2026-12-27
Status: Preregistered prior to any model call.

Directly resolves Gaps 3 & 4 of `ICML_READINESS.md` (12-26-2026): demonstrating real system-level deployment leaderboard ranking reversals (Bradley-Terry Elo shifts & pairwise rank inversions) on Chatbot Arena 140k AND verifying generated label-exchange instability on 100% objective verifiable ground truth (RewardBench `math-prm` + `hep-python`, zero human subjectivity).

- `PREREG.md`: Committed before any model inference.
- `scripts/`: `build_exp54_cohorts.py`, `run_exp54_vllm.py`, `analyze_exp54.py`, `crosscheck_exp54.py`.
- `results/`: Numerical manifests, per-battle / per-pair verdicts & logprobs (no raw conversation text committed), `summary_exp54.json`, `verification_exp54.json`.
- `figures/`: `fig_exp54_arena_leaderboard_and_objective.{pdf,png}`.
- `tests/`: `test_exp54.py`.
