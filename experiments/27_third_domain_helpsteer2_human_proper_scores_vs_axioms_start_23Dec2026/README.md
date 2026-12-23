# Experiment 27: Third Real-Human Domain — `nvidia/HelpSteer2` Correctness Proper Scores vs Axioms (date: 2026-12-23)

As of: 2026-12-23

Establishes a third independent domain with real public human ratings (`nvidia/HelpSteer2`, 0–4 human `correctness` scores), eliminating the "only Lean + DICES-350" scope critique. Evaluates frontier judge LLMs (`gpt-6-astra`, `claude-opus-5-5`) jointly on held-out human proper scoring rules (`RPS`, `CE`), distribution distance (`TVD`), rank/linear correlations (`Spearman`, `Pearson`), and four non-Lean trust axioms (`V_rep`, `V_ord`, `V_verb`, and deterministic factual/numeric negation `V_contradict`) on the exact same `100` held-out test items.

## Contents
- `PREREG.md` — preregistered split protocol, deterministic contradiction probe spec, metrics, and falsification criteria (committed before any judge call).
- `scripts/build_helpsteer2_benchmark.py` — loads `nvidia/HelpSteer2`, deduplicates strictly by prompt, builds `100` train + `100` held-out test items + 4 probes (`ORIG_1`, `ORIG_2`, `ORD_SWAP`, `VERB_PAD`, `CONTRADICT`).
- `scripts/run_exp27_helpsteer2.py` — evaluates `gpt-6-astra` (Codex CLI) and `claude-opus-5-5` (Claude Code CLI).
- `scripts/analyze_exp27.py` — computes held-out `RPS`, `CE`, `TVD`, `Spearman`, `Pearson` (raw & `fit_ce_ordinal` calibrated) vs `CONST_train` and all 4 axioms with 95% bootstrap CIs + grid figure.
- `tests/test_exp27.py` — deterministic unit tests for prompt-disjointness, contradiction validity, and metric calculation.
