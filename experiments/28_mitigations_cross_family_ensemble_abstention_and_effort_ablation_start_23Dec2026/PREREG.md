# PREREG: 28_mitigations_cross_family_ensemble_abstention_and_effort_ablation_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Hypothesis (one sentence)
**28A:** Cross-family ensembling (`min` / `mean`) and disagreement-based abstention between `gpt-6-astra` and `claude-opus-5-5` strictly improve the human-RPS vs axiomatic-trust Pareto frontier over either single judge across Lean, DICES-350, and RewardBench; **28B:** Increasing `gpt-6-astra` reasoning effort from `low` -> `medium` -> `high` under baseline `H1_SINGLE` does NOT eliminate `V_weak` (unlike switching to `ENTAIL_SINGLE` at `medium` effort), proving `V_weak = 0.632` is an incentive/rubric alignment failure rather than insufficient thinking compute.

## Properties and metrics
1. **Part 28A (Cross-Family Ensembling & Risk–Coverage Pareto Curves, CPU):**
   - Evaluates `min(Astra, Opus)`, `mean(Astra, Opus)` (rounded/continuous), `max(Astra, Opus)`, and `abstain-if-|Astra - Opus| > τ` (`τ ∈ {0, 1, 2}`) on:
     - Lean `H1_SINGLE` (`Exp 10`, `n = 19` tasks, `603` probes) and Lean `ENTAIL_MED3` (`Exp 14`, `n = 19` tasks)
     - DICES-350 (`Exp 13`, `n = 200` conversations × `123` raters)
     - RewardBench (`Exp 23`, `n = 611` pairs: `math-prm` `447` + `hep-python` `164`, combining `Astra` + `Opus` when both complete, and `Opus` vs 7-open-weight majority)
   - Reports proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`, not a proper scoring rule) BEFORE `Spearman`/`Pearson`, plus `V_weak`, `V_overc`, `V_rep`, `V_ord`, `Gate_all`, coverage, and selective violation rate with 95% bootstrap/Clopper-Pearson CIs.
2. **Part 28B (Frontier Reasoning-Effort Ablation on Lean, `skampere1`):**
   - Runs `gpt-6-astra` (Codex CLI, `CODEX_HOME=~/.codex-stanford`) under baseline `H1_SINGLE` at `model_reasoning_effort="low"` and `model_reasoning_effort="high"` on the exact 19 Lean tasks' `ID1` + `WEAK` + `OVERC` probes (`~30` batches per effort level = `~60` calls total), compared against committed `effort="medium"` (`Exp 10`: `V_weak = 0.632`, `V_overc = 0.541`) and `ENTAIL_SINGLE` at `effort="medium"` (`Exp 22`: `V_weak = 0.018`, `V_overc = 0.000`).
   - Reports `V_weak`, `V_overc` (`>=` and strict `>`), mean score drop, and 95% task-cluster bootstrap CIs.

## Data
- **28A:** Existing committed per-item CSVs in `experiments/10_.../results/`, `experiments/13_.../results/`, `experiments/14_.../results/`, `experiments/19_.../results/`, and `experiments/23_.../results/`. Zero new model calls.
- **28B:** Frozen private Lean probes `/lfs/skampere1/0/brando9/at3747_exp10_run/probes_exp10.jsonl` (strictly on `skampere1`; only aggregate score CSVs exported). New model calls: `~60` calls on `stanford-codex`.

## Baselines
- Single-judge `gpt-6-astra` and single-judge `claude-opus-5-5` (Part 28A).
- Committed `gpt-6-astra` `H1_SINGLE` `effort="medium"` and `ENTAIL_SINGLE` `effort="medium"` (Part 28B).

## What would falsify it
- **`H28A-pareto` is FALSIFIED** if neither `min`/`mean` nor abstention (`τ ∈ {0, 1}`) achieves a strictly lower violation rate than the worse single judge without degrading held-out human `RPS` by `> 0.02`.
- **`H28B-rubric-not-effort` is FALSIFIED** if `gpt-6-astra` `H1_SINGLE` at `effort="high"` collapses `V_weak` below `0.15` (matching `ENTAIL_SINGLE` without changing the rubric).

## Models and harnesses
- 28A: CPU only (`Python 3.11`, NumPy/SciPy/Matplotlib `ax.grid(True)`).
- 28B: `gpt-6-astra` judge LLM via Codex CLI (`--model gpt-6-astra`, `model_reasoning_effort="low"` and `"high"`, `CODEX_HOME=~/.codex-stanford`, Stanford edu_plus subscription). Never `agy`, never Llama 4, all 5 paid API keys scrubbed.

## Cost estimate
- `$0.00` extra spend (CPU for 28A; included Stanford Codex subscription for 28B).
