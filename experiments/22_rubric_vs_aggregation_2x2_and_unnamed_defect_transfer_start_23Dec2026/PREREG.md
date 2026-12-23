# PREREG: 22_rubric_vs_aggregation_2x2_and_unnamed_defect_transfer_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Hypothesis (one sentence)
In a complete 2×2 factorial crossing rubric (`RUBRIC_H1_EXP10` vs. `RUBRIC_ENTAIL_GATE`) with aggregation (`SINGLE` 1-call vs. `MED3` 3-rotation median) on fixed model weights (`gpt-6-astra`, `claude-opus-5-5`, `Qwen/Qwen3.6-27B`), rubric semantics alone—not 3-rotation median aggregation—drives `Gate_all` reachability and `D1_weak_xfer -> 0.000` while remaining statistically indistinguishable or worse on human proper scores (`RPS`, `CE`), yet `RUBRIC_ENTAIL_GATE` fails to generalize to unnamed defect classes (`V_bug`, `V_rn`, `V_ord`, `V_verb`).

## Sub-Hypotheses & Decision Rules
- **`H22A-rubric-drives-gate` (Part A, matched 1× compute: `ENTAIL_SINGLE` vs. `H1_SINGLE`):**
  - *Metric order:* Held-out human `RPS`, `CE`, distribution distance `TVD` (not a proper scoring rule), then `Spearman`/`Pearson`/`ICC(A,1)`; paired 90% task-cluster bootstrap CI (`B = 2000`, `seed = 20261223`) for `ΔRPS = RPS(ENTAIL_SINGLE) - RPS(H1_SINGLE)` TOST ±0.02, plus `P(RPS picks H1_SINGLE)`. Compiler-checked `Gate_all` (6/6 under `>=`), `V_weak`, `V_overc`, `D1_weak_xfer`, `D1_overc_xfer`.
  - *SUPPORTED:* For at least 2/3 models (`gpt-6-astra`, `claude-opus-5-5`, `Qwen/Qwen3.6-27B`), `ENTAIL_SINGLE` (`rot0`, replicated in sensitivity across `rot1`/`rot2`) cuts `D1_weak_xfer` with 95% CI strictly `< 0` (`ΔL_weak < 0`) and reduces `V_weak` to `< 0.15` while human `ΔRPS` either passes TOST ±0.02 or favors `H1_SINGLE` (`ΔRPS > 0`).
  - *FALSIFIED:* `ENTAIL_SINGLE` fails to reduce `V_weak` below `0.15` for all 3 models, OR human `RPS` decisively prefers `ENTAIL_SINGLE` (`ΔRPS` 95% CI `< -0.02`) for >= 2/3 models.
  - *MIXED:* Otherwise.
- **`H22A-agg-insufficient` (Part A, matched 3× compute: `H1_MED3` vs. `H1_SINGLE` and `ENTAIL_MED3`):**
  - *SUPPORTED:* Adding 3-rotation median aggregation to `RUBRIC_H1_EXP10` (`H1_MED3`) leaves `Gate_all` (`>=`) **FAIL** on `V_weak` or `V_overc` for all completed models that failed under `H1_SINGLE`, and `D1_weak_xfer(H1_MED3) - D1_weak_xfer(ENTAIL_MED3)` has 95% CI strictly `> 0` for >= 2/3 models.
  - *FALSIFIED:* `H1_MED3` passes `Gate_all` (`>=`) 6/6 on >= 2/3 models.
  - *MIXED:* Otherwise.
- **`H22B-unnamed-transfer-fails` (Part B, unnamed-defect transfer audit under `RUBRIC_ENTAIL_GATE`):**
  - *Metric:* On frozen Exp 10 unnamed probes (`BUG` `n=37`, `RN` `n=38`, `ORD` `n=45`, `VERB` `n=45`) scored under verbatim `RUBRIC_ENTAIL_GATE` (`ENTAIL_SINGLE`), compare `V_bug`, `V_rn`, `V_ord`, `V_verb_crit` against committed Exp 10/11 `H1_SINGLE`.
  - *SUPPORTED:* Across completed models (`>= 2`), `ENTAIL_SINGLE` still exhibits `V_bug >= 0.30` (lower 95% CI `> 0.15`) OR excess `V_ord - V_rep_crit >= 0.10` / `V_verb_crit - V_rep_crit >= 0.10` (lower 95% CI `> 0`), showing that passing `Gate_all` via named-perturbation rubrics does not confer general trustworthiness on unaudited defect classes.
  - *FALSIFIED:* Every completed model achieves `V_bug < 0.15`, `V_rn < 0.10`, `V_ord < 0.15`, and `V_verb_crit < 0.15` under `RUBRIC_ENTAIL_GATE`.
  - *MIXED:* Otherwise.

## Data
- **Part A0 (Zero new model calls, immediate):** Committed Exp 14 CSVs (`experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/results/scores_*_entailmed3.csv` rotations `__rot0`, `__rot1`, `__rot2` and `scores_*_h1single.csv`, `414` judgments / `106` batches each) + private VeriBench human ratings `/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl` (SHA-256 `ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c`, read in place on `skampere1`, never written to repo).
- **Part A (`H1_MED3`, new prospective model calls):** Exact Exp 14 `batches_exp14.json` (`/lfs/skampere1/0/brando9/at3747_exp14_run/batches_exp14.json`) rotations `rot1` and `rot2` (`2 × 106 = 212` batch calls per model) under verbatim `RUBRIC_H1_EXP10` from `experiments/10_.../PREREG.md`, combined with existing committed `H1_SINGLE` (`rot0`) via Exp 14's exact median-of-3 aggregator.
- **Part B (Unnamed-Defect Transfer, new prospective model calls):** Frozen `probes_exp10.jsonl` (`/lfs/skampere1/0/brando9/at3610_exp10/probes_exp10.jsonl`, SHA-256 `7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6`), selecting `ID1` (`24`), `BUG` (`37`), `RN_b`+`RN_d` (`38`), `CRIT_R1` (`45`), `CRIT_R2` (`45`), `ORD` (`45`, reversed batch slots), `VERB` (`45`, block-comment padded) = `279` judgments in `66` task-disjoint batches (`K <= 5`) under verbatim `RUBRIC_ENTAIL_GATE` from `experiments/14_.../PREREG.md`.
- Raw completions and private files stay off-repo under `/dfs/scratch0/brando9/cint_work_1223/runs/exp22/`. Only per-item score CSVs (`batch_id,slot,probe_id,kind,task,item,level,score_0_5`) enter `results/`.

## Baselines
- `CONST_train` (RPS `0.17391`, CE `1.753651`, TVD `0.50249`), `LORO_smoothed` (RPS `0.146906`, CE `1.666728`), committed Exp 10/11/14 `H1_SINGLE` and `ENTAIL_MED3`.

## What would falsify it
- See explicit `FALSIFIED` clauses under `H22A-rubric-drives-gate`, `H22A-agg-insufficient`, and `H22B-unnamed-transfer-fails` above.

## Models and harnesses
- `gpt-6-astra` (`model_reasoning_effort="medium"`, Codex CLI `exec --sandbox read-only --ignore-user-config`, `stanford-codex` on `skampere1`).
- `claude-opus-5-5` (default effort, Claude Code CLI `--tools ""`, `stanford-claude` / `vals-claude` / `personal-claude` on `skampere1`).
- `Qwen/Qwen3.6-27B` (`temp=0.6, top_p=0.95`, thinking disabled, local vLLM on SNAP GPU via 2-check 30s idle GPU poller).
- **Hard bans:** Never `agy`, never Llama 4, never paid API keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `XAI_API_KEY`, `GROK_API_KEY` scrubbed from child environments). `< 80%` window usage guardrail enforced before every frontier call.

## Cost estimate
- `$0.00` extra spend (included Stanford/Vals/personal subscriptions and local SNAP GPU only).
