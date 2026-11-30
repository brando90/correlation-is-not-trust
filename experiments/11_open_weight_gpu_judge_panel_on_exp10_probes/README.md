# Experiment 11 (2026-11-30): Open-weight GPU judge panel on frozen Experiment 10 probes

**Date:** 2026-11-30 (as of 2026-11-30)
**Status:** done (primary Qwen arms complete; `phi4_14b` PARTIAL / excluded). See [`RESULTS.md`](RESULTS.md).

Same frozen Experiment 10 bundle (`seed=20261128`, `K=5`, `121` batches, `603` judgments), same `RUBRIC_H1_EXP10`, same proper-score cuts (`RPS`, `CE`, `TVD` first; Spearman and `ICC(A,1)` second). Three local judge LLMs on SNAP `skampere3` (B200 183 GB, vLLM `v0.21.0`, `$0.00` extra API spend):

| Arm | Judge LLM |
|---|---|
| `qwen36_27b` | `Qwen/Qwen3.6-27B` |
| `qwen3_coder_30b` | `Qwen/Qwen3-Coder-30B-A3B-Instruct` |
| `phi4_14b` | `microsoft/phi-4` |

- **Design (committed before any GPU call):** [`PREREG.md`](PREREG.md)
- **Results:** [`RESULTS.md`](RESULTS.md) (`H11-proper`, `H11-order`, `H11-verb` supported; `H11-ati-prospective` mixed; `phi4_14b` excluded at `20/603`)
- **Runner (stdlib only):** [`scripts/run_vllm_judges.py`](scripts/run_vllm_judges.py)
- **Analysis:** [`scripts/analysis.py`](scripts/analysis.py)
- **Tests:** [`tests/test_exp11.py`](tests/test_exp11.py)

Private `probes_exp10.jsonl` and `batches_exp10.json` stay off this repository. The runner checks their SHA-256 before the first request and writes checkpoints outside the git tree.

```bash
python3 -m unittest discover -s experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/tests -v
```

Start one local vLLM server for the cached weights, then score that arm. Repeat for the other two models. Checkpoints in `--out/batches_<arm>/` make a rerun skip finished batches.

```bash
python3 experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/scripts/run_vllm_judges.py \
  --arm qwen36_27b \
  --model Qwen/Qwen3.6-27B \
  --base-url http://127.0.0.1:8000 \
  --probes /PATH/probes_exp10.jsonl \
  --batches /PATH/batches_exp10.json \
  --out /PATH/exp11_qwen36_27b \
  --max-workers 8 \
  --max-tokens 4096 \
  --temperature 0.0 \
  --max-retries 3
```

```bash
python3 experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/scripts/run_vllm_judges.py \
  --arm qwen3_coder_30b \
  --model Qwen/Qwen3-Coder-30B-A3B-Instruct \
  --base-url http://127.0.0.1:8000 \
  --probes /PATH/probes_exp10.jsonl \
  --batches /PATH/batches_exp10.json \
  --out /PATH/exp11_qwen3_coder_30b \
  --max-workers 8 \
  --max-tokens 4096 \
  --temperature 0.0 \
  --max-retries 3
```

```bash
python3 experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/scripts/run_vllm_judges.py \
  --arm phi4_14b \
  --model microsoft/phi-4 \
  --base-url http://127.0.0.1:8000 \
  --probes /PATH/probes_exp10.jsonl \
  --batches /PATH/batches_exp10.json \
  --out /PATH/exp11_phi4_14b \
  --max-workers 8 \
  --max-tokens 4096 \
  --temperature 0.0 \
  --max-retries 3
```

`--probes` must hash to `7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6`. `--batches` must hash to `ea609ef6b02e07c396671ec90e043b8a35fd2c2dae0af69a5d69896086352070`. Copy only `scores_<arm>.csv` (8 columns) back into `results/` before analysis. Analysis also accepts the off-repo paths and checks those hashes:

```bash
python3 experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/scripts/analysis.py \
  --results-dir experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/results \
  --probes /PATH/probes_exp10.jsonl \
  --batches /PATH/batches_exp10.json
```
