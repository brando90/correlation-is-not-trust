# Experiment 11 results directory (2026-11-30)

As of 2026-11-30 this directory has no judge scores. After the SNAP `skampere3` run, commit only public files:

- `scores_qwen36_27b.csv`, `scores_qwen3_coder_30b.csv`, `scores_phi4_14b.csv` (8 columns: `batch_id,slot,probe_id,kind,task,item,level,score_0_5`)
- `summary.json`, `arm_metrics.csv`, `factorial_order_verb.csv`, `ati_prospective.csv`, `canonical_lines.txt`
- `fig1_prospective_proper_vs_axioms.png`, `fig2_order_and_verbosity_factorial.png`, `fig3_frozen_ati_prospective_validation.png`

Do not commit `probes_exp10.jsonl`, `batches_exp10.json`, Lean files, human TSVs, prompts, raw completions, or checkpoint JSON from `--out`.
