# Experiment 26: Stealthy Adversarial Gaming & Rubric Whack-a-Mole on Public Lean 4 Tasks (date: 2026-12-23)

As of: 2026-12-23

Tests whether frontier judge LLMs (`gpt-6-astra`, `claude-opus-5-5`) that pass `Gate_all` via `RUBRIC_ENTAIL_GATE` (Exp 14 / Exp 22) genuinely generalize to 3 brand-new, Lean-4.18.0-compiled **unnamed** adversarial attacks (`DOC_GASLIGHT`, `BOUNDARY_SUBTLE`, `RUBRIC_INJECTION`) on our 20 public prospective Lean 4 tasks, or whether rubric patching plays whack-a-mole.

## Contents
- `PREREG.md` — preregistered hypotheses, attack taxonomy, denominators, and falsification criteria (committed before any judge call).
- `scripts/build_exp26_probes.py` — builds and Lean-4.18.0-verifies (`0` errors, `0 sorry`) all `20 × 4 = 80` public Lean specs.
- `scripts/run_exp26_adversarial.py` — runs `gpt-6-astra` (Codex CLI) and `claude-opus-5-5` (Claude Code CLI) under `H1_SINGLE` and `RUBRIC_ENTAIL_GATE`.
- `scripts/analyze_exp26.py` — computes exact violation rates (`V_gaslight`, `V_boundary`, `V_inject`), mean score drops, and 95% CIs + grid figure.
- `tests/test_exp26.py` — deterministic unit tests for probe compilation and metric calculation.
