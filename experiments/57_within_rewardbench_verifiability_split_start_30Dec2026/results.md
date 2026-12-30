# Experiment 57 live results (12-30-2026)

**Status:** RUNNING (started 12-30-2026 16:38 CST); preference `native_think` still in progress
**Last updated:** 12-30-2026 17:15 CST

| Phase | Status |
|---|---|
| PREREG freeze | DONE (`91275de`) |
| Cohort plan | DONE (`100` verifiable + `100` preference; `2,000` planned calls) |
| GPU inference | IN PROGRESS (`1,772/2,000` cells: three complete CSVs `1,500` + preference `native_think` `272/500`) |
| Analysis / crosscheck | PENDING full `2,000/2,000` |

## Harvest update (17:15 CST)
- Host: `mercury2`, tmux `cint_exp57`, PIDs `2190904` (`run_exp57_vllm.py`) and `2192716` (`VLLM::EngineCore`)
- GPUs: `0–3` A4000, TP=4, `vLLM 0.17.1`, `Qwen/Qwen3-14B`, `T=0`, `bf16`
- Complete CSVs: `verifiable_qwen3_14b_bare_nothink.csv` `500/500` valid; `preference_qwen3_14b_bare_nothink.csv` `500/500` valid; `verifiable_qwen3_14b_native_think.csv` `483/500` valid (`17` `TRUNC_THINK`)
- In progress: `preference_qwen3_14b_native_think.csv.part` `272/500` at 17:15 CST
- Next harvest: `scp brando9@mercury2.stanford.edu:/lfs/mercury2/0/brando9/cint_exp57/results/*.csv experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results/`

Primary `H57` tests are not scored until the preference `native_think` arm finishes.

**TLDR-end:** [correlation-is-not-trust: Exp 57] Preference native_think at 272/500; primary hypotheses still unscored.
