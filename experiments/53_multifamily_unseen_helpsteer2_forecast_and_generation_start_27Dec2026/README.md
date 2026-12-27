# Experiment 53: Five-Family Unseen-Prompt Matched Forecast vs. Generated-Choice Instability (date: 2026-12-27)

Date: 2026-12-27
Status: Preregistered prior to any model call.

Directly resolves Gaps 1 & 2 of `ICML_READINESS.md` (12-26-2026): single 7B model, reused 200 HelpSteer2 prompts, and unresolved simultaneous length-baseline contrast in Exp 52.

- `PREREG.md`: Committed before any model inference.
- `scripts/`: `build_exp53_cohort.py`, `run_exp53_vllm.py`, `analyze_exp53.py`, `crosscheck_exp53.py`.
- `results/`: Numerical manifests, hashed IDs, per-call scores/verdicts (no raw response text committed), `summary_exp53.json`, `verification_exp53.json`.
- `figures/`: `fig_exp53_multifamily_joint.{pdf,png}`.
- `tests/`: `test_exp53.py`.
