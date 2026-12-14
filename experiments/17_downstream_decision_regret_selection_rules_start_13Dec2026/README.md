# Exp 17: downstream-decision regret of judge-selection rules (start 2026-12-13)

**Date:** 2026-12-13 (America/Los_Angeles). **Status:** pre-registered ([PREREG.md](PREREG.md)); results in `RESULTS.md` when run.

**Question:** Does choosing a judge LLM by human correlation (or by a proper score such as `RPS`) instead of by a property audit lead to worse **eval decisions**, scored against Lean-verified ground truth?

**How:** CPU-only reanalysis of the committed per-item score files of Exps 10/11/14/15 (one frozen Exp 10 probe pool, 17 complete judge configs). Selection rules `CORR`, `CORR+CAL`, `RPS`, `PROP` (property gate) choose a judge on half the tasks; the chosen judge's best-of-n / pairwise / severity-ladder decisions are scored on the other half. 2000 task-cluster bootstrap draws, seed `20261128`. No model calls, `$0`.

Run: `python3 experiments/17_downstream_decision_regret_selection_rules_start_13Dec2026/scripts/analysis.py` · Tests: `python3 -m pytest experiments/17_downstream_decision_regret_selection_rules_start_13Dec2026/tests -q`
