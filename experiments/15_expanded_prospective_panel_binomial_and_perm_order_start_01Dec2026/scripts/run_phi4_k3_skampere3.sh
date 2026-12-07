#!/usr/bin/env bash
# Experiment 15 phi4_14b_k3 driver for SNAP skampere3 (2026-12-01).
# Waits for an idle B200 (memory.used <= 100 MiB AND no compute process on it, confirmed twice
# 60 s apart), re-checking every 5 min for up to 3 h; then serves microsoft/phi-4 with the
# PREREG command (vLLM 0.21.0 venv used by Exp 11) and runs run_vllm_judges_k3.py.
# Never touches a GPU with any memory used or any compute app. Never downloads weights.
set -uo pipefail
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
export HOME=/lfs/skampere3/0/brando9
export HF_HOME=/lfs/skampere3/0/brando9/.cache/huggingface
export HF_HUB_OFFLINE=1
export CUDA_HOME=/usr/local/cuda-12.8
export PATH="/usr/local/cuda-12.8/bin:${PATH:-}"
export VLLM_USE_FLASHINFER_SAMPLER=0
RUN=/lfs/skampere3/0/brando9/at3747_exp15_run
M=$RUN/mirror/experiments/15_expanded_prospective_panel_binomial_and_perm_order_start_01Dec2026/scripts
VLLM_BIN=/lfs/skampere3/0/brando9/vb116_fresh_runtime/venv/bin/vllm
PROBES=/lfs/skampere3/0/brando9/at3611_exp11/probes_exp10.jsonl
PORT=8004
LOG=$RUN/logs/phi4_driver.log
mkdir -p $RUN/logs
echo "[$(date -Is)] driver start (vllm $($VLLM_BIN --version 2>/dev/null | tail -1))" >> $LOG

idle_gpus() {
  python3 - <<'PY'
import subprocess
rows = subprocess.check_output(["nvidia-smi", "--query-gpu=index,uuid,memory.used", "--format=csv,noheader,nounits"], text=True).splitlines()
apps = subprocess.check_output(["nvidia-smi", "--query-compute-apps=gpu_uuid", "--format=csv,noheader"], text=True).split()
busy = set(a.strip() for a in apps)
print(" ".join(r.split(",")[0].strip() for r in rows if float(r.split(",")[2]) <= 100 and r.split(",")[1].strip() not in busy))
PY
}

GPU=""
for i in $(seq 0 36); do  # 37 checks x 5 min = 3 h
  a=$(idle_gpus)
  echo "[$(date -Is)] check $i idle=[$a] $(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ' ')" >> $LOG
  if [[ -n "$a" ]]; then
    sleep 60
    b=$(idle_gpus)
    for g in $a; do
      if [[ " $b " == *" $g "* ]]; then GPU=$g; break; fi
    done
    [[ -n "$GPU" ]] && break
  fi
  sleep 300
done
if [[ -z "$GPU" ]]; then
  echo "[$(date -Is)] NO_IDLE_GPU after 3 h; phi4_14b_k3 blocked" >> $LOG
  echo "BLOCKED no idle skampere3 GPU in 3h $(date -Is)" > $RUN/BLOCKED_phi4_14b_k3.txt
  exit 3
fi
echo "[$(date -Is)] launching on GPU $GPU: $(nvidia-smi -i $GPU --query-gpu=index,memory.used --format=csv,noheader)" >> $LOG
CUDA_VISIBLE_DEVICES=$GPU $VLLM_BIN serve microsoft/phi-4 --port $PORT --max-model-len 16384 \
  --attention-config.backend FLASH_ATTN \
  --kernel-config '{"enable_flashinfer_autotune": false, "moe_backend": "triton"}' \
  > $RUN/logs/vllm_phi4.log 2>&1 &
VPID=$!
trap 'kill $VPID 2>/dev/null; wait $VPID 2>/dev/null' EXIT
for i in $(seq 1 180); do
  kill -0 $VPID 2>/dev/null || { echo "[$(date -Is)] vLLM died at startup" >> $LOG; tail -40 $RUN/logs/vllm_phi4.log >> $LOG; exit 4; }
  [[ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 http://127.0.0.1:$PORT/v1/models)" == "200" ]] && break
  sleep 5
done
echo "[$(date -Is)] vLLM healthy; running judges" >> $LOG
cd $M && python3 run_vllm_judges_k3.py --config phi4_14b_k3 --probes $PROBES --plan $RUN/batches_exp15.json --out $RUN/vllm \
  --base-url http://127.0.0.1:$PORT --workers 16 --host-label skampere3 --gpu-label "skampere3 B200 GPU $GPU" \
  --vllm-version "$($VLLM_BIN --version 2>/dev/null | tail -1)" >> $RUN/logs/run_phi4_14b_k3.log 2>&1
echo "[$(date -Is)] judge exit=$?" >> $LOG
echo "DONE $(date -Is)" > $RUN/DONE_phi4_14b_k3.txt
