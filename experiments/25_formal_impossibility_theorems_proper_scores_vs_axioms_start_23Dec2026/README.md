# Experiment 25: Formal Impossibility Theorems & Quadratic-vs-Linear Sample-Complexity Separation (date: 2026-12-23)

As of: 2026-12-23

Machine-checked Lean 4.18.0 (`0 sorry`, zero external Mathlib dependencies) formal proofs explaining mathematically *why* strictly proper scoring rules (Ranked Probability Score `RPS`, Cross-Entropy `CE`, Brier) and distribution/rank metrics (`TVD`, `Spearman`, `Pearson`) cannot certify axiomatic judge properties, paired with an empirical verification of the quadratic-vs-linear sample-complexity separation across all committed judges in this repository.

## Contents
- `PREREG.md` — preregistered theorem statements, empirical scaling hypotheses, and falsification criteria (committed before execution).
- `lean/FormalImpossibility.lean` — standalone Lean 4.18.0 formalization of Theorems 1–3 (`#print axioms` verified `0 sorry`).
- `scripts/verify_scaling_law.py` — Lean verification harness + empirical scaling analysis across Exp 03/07/10/11/13/14/15/20E/22/24B.
- `tests/test_exp25.py` — deterministic unit tests verifying Lean proof compilation and scaling metrics.
- `results/` — JSON summary, figures (`ax.grid(True)`), and `RESULTS.md`.
