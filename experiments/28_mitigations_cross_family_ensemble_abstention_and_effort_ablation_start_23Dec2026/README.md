# Experiment 28: Practical Mitigations — Cross-Family Ensembling, Abstention Pareto Curves & Reasoning-Effort Ablation (date: 2026-12-23)

As of: 2026-12-23

Answers Reviewer 2's and Sanmi Koyejo's "so what should practitioners do?" question across two arms:
- **Part 28A (CPU, `$0`):** Cross-family frontier ensembling (`min`, `mean`, `max`, and `abstain-if-|Astra - Opus| > τ` risk–coverage Pareto curves) across Lean (`Exp 10/14` `H1_SINGLE` & `ENTAIL_MED3`), DICES-350 (`Exp 13`), and RewardBench (`Exp 23`).
- **Part 28B (`skampere1`, `stanford-codex`, `$0.00`):** Reasoning-effort ablation (`effort="low"` vs committed `effort="medium"` vs `effort="high"`) on `gpt-6-astra` across the 19 Lean tasks' `ID1`+`WEAK`+`OVERC` probes to separate compute scaling from rubric/incentive alignment.

## Contents
- `PREREG.md` — preregistered hypotheses, ensemble rules, effort levels, and falsification criteria (committed before any run).
- `scripts/run_exp28a_ensembles.py` — evaluates cross-family ensembles and abstention Pareto curves across Lean, DICES-350, and RewardBench.
- `scripts/run_exp28b_effort_ablation.py` — runs `gpt-6-astra` at `effort="low"` and `effort="high"` on `skampere1` Lean probes (`ID1`+`WEAK`+`OVERC`).
- `tests/test_exp28.py` — deterministic unit tests for ensemble aggregation and abstention risk–coverage curves.
