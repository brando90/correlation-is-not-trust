#!/bin/bash
# Launch Exp 57 on four empty mercury2 A4000 GPUs with teardown on EXIT.
set -euo pipefail
export PYTHONNOUSERSITE=1
unset PYTHONPATH || true

# mercury2 bashrc pins CUDA_VISIBLE_DEVICES=0; override to four empty A4000s.
GPUS="${EXP57_GPUS:-0,1,2,3}"
export CUDA_VISIBLE_DEVICES="$GPUS"
VENV=/lfs/mercury2/0/brando9/cint_exp57_venv
ROOT=/lfs/mercury2/0/brando9/cint_exp57
MODEL=/dfs/scratch0/brando9/e62/models/Qwen3-14B
PLAN="$ROOT/exp57_gpu_plan.json"
OUT="$ROOT/results"
LOG="$ROOT/run_exp57.log"

cleanup() {
  echo "[cleanup] tearing down Exp 57 GPU processes" | tee -a "$LOG"
  pkill -f "run_exp57_vllm.py" 2>/dev/null || true
  sleep 2
  nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv | tee -a "$LOG"
}
trap cleanup EXIT

mkdir -p "$OUT" "$ROOT"
source "$VENV/bin/activate"
echo "[launch] host=$(hostname) gpus=$CUDA_VISIBLE_DEVICES date=$(date -Is)" | tee -a "$LOG"
nvidia-smi --query-gpu=index,memory.used,utilization.gpu --format=csv | tee -a "$LOG"

python -u "$ROOT/run_exp57_vllm.py" \
  --model-id "$MODEL" \
  --model-tag qwen3_14b \
  --plan "$PLAN" \
  --out-dir "$OUT" \
  --gpu-util 0.90 \
  --max-seqs 8 \
  --tp 4 \
  --regimes bare_nothink native_think \
  2>&1 | tee -a "$LOG"
