# Experiment 20 — Reviewer 2 CPU Stress Tests (20A–20E)

Registered retrospective CPU stress tests (`PREREG.md` committed at `d570a11` before running any script; `$0.00` API spend):

- **20A** (`scripts/run_20a_rubric_tost.py` $\to$ `results/summary_20a.json`): Same weights, different rubric (Exp 14 TOST $\pm 0.02$ on human RPS vs weakening loss).
- **20B** (`scripts/run_20b_order_avg_and_pw_vs_pt.py` $\to$ `results/summary_20b.json`): Order-averaging risk–coverage policy + pointwise vs pairwise on 132 Lean CORE pairs.
- **20C** (`scripts/run_20c_task_disjoint_selection.py` $\to$ `results/summary_20c.json`): Strictly task-disjoint outer-split selection rules (`R = 200`).
- **20D** (`scripts/run_20d_h1_base_rate_glm.py` $\to$ `results/summary_20d.json`): Exp 03 H1 base-rate & family-clustered dose-response GLM (56 configs, 6 base families).
- **20E** (`scripts/run_20e_human_power_mde.py` $\to$ `results/summary_20e.json`): Human-side power & MDE curve ($n \in \{15..240\}$) vs Lean probe power.

See `RESULTS.md` for full tables, caveats, and figures.

- **Verdict correction (12-21-2026, final QA):** `results/summary_20d.json` records `H20D_dose_response: SUPPORTED` as written by the analysis script, which checked only the thresholded `V_rep > 0.25` endpoint. Because the preregistered continuous `V_rep` slope excludes 0 (-0.236 [-0.425, -0.047]), the corrected verdict is **PARTIAL**; the JSON is left unchanged as the raw script output.
