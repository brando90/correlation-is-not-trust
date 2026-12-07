#!/usr/bin/env bash
# Experiment 15 (2026-12-01): sequential open-weight queue on skampere1.
# For each model: verify the target GPU is idle (memory.used <= 100 MiB and no compute app)
# immediately before launch (prefer GPU 4; else another verified idle GPU), serve with the
# PREREG command, run run_vllm_judges_k3.py, stop the server. Weights must be cached
# (HF_HUB_OFFLINE=1: nothing is downloaded).
set -uo pipefail
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
export HF_HUB_OFFLINE=1
RUN=/lfs/skampere1/0/brando9/at3747_exp15_run
SCRIPTS=$(cd "$(dirname "$0")" && pwd)
VLLM=/lfs/skampere1/0/brando9/.local/bin/vllm
PROBES=/lfs/skampere1/0/brando9/at3610_exp10/probes_exp10.jsonl
LOG=$RUN/logs/qwen_queue.log
QUEUE=("$@")  # config:model[@local_snapshot_path] (path used when the HF cache lacks refs/main; served under the model name)

idle_gpus() {
  python3 - <<'PY'
import subprocess
rows = subprocess.check_output(["nvidia-smi", "--query-gpu=index,uuid,memory.used", "--format=csv,noheader,nounits"], text=True).splitlines()
busy = set(subprocess.check_output(["nvidia-smi", "--query-compute-apps=gpu_uuid", "--format=csv,noheader"], text=True).split())
print(" ".join(r.split(",")[0].strip() for r in rows if float(r.split(",")[2]) <= 100 and r.split(",")[1].strip() not in busy))
PY
}

for spec in "${QUEUE[@]}"; do
  cfg=${spec%%:*}; rest=${spec#*:}; model=${rest%%@*}; src=$model; [[ "$rest" == *@* ]] && src=${rest#*@}
  GPU=""
  for i in $(seq 0 36); do
    idle=$(idle_gpus)
    if [[ " $idle " == *" 4 "* ]]; then GPU=4; else GPU=$(echo $idle | awk '{print $NF}'); fi
    [[ -n "$GPU" ]] && break
    echo "[$(date -Is)] $cfg: no idle GPU ($(nvidia-smi --query-gpu=index,memory.used --format=csv,noheader | tr '\n' ' ')); retry in 5 min" >> $LOG
    sleep 300
  done
  if [[ -z "$GPU" ]]; then echo "[$(date -Is)] $cfg: BLOCKED no idle GPU for 3 h" >> $LOG; echo "$cfg blocked" > $RUN/BLOCKED_$cfg.txt; continue; fi
  echo "[$(date -Is)] $cfg: launching $model on GPU $GPU ($(nvidia-smi -i $GPU --query-gpu=memory.used --format=csv,noheader))" >> $LOG
  CUDA_VISIBLE_DEVICES=$GPU $VLLM serve "$src" --served-model-name "$model" --port 8004 --max-model-len 32768 > $RUN/logs/vllm_$cfg.log 2>&1 &
  VPID=$!
  ok=0
  for i in $(seq 1 240); do
    kill -0 $VPID 2>/dev/null || break
    [[ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 http://127.0.0.1:8004/v1/models)" == "200" ]] && { ok=1; break; }
    sleep 5
  done
  if [[ $ok != 1 ]]; then
    echo "[$(date -Is)] $cfg: vLLM failed to start (see vllm_$cfg.log)" >> $LOG
    kill $VPID 2>/dev/null; wait $VPID 2>/dev/null
    echo "$cfg vllm failed to start" > $RUN/FAILED_$cfg.txt
    continue
  fi
  python3 $SCRIPTS/run_vllm_judges_k3.py --config $cfg --probes $PROBES --plan $RUN/batches_exp15.json --out $RUN/vllm \
    --workers 16 --gpu-label "skampere1 GPU $GPU (NVIDIA A100-SXM4-80GB)" --vllm-version "$($VLLM --version 2>/dev/null | tail -1)" \
    > $RUN/logs/run_$cfg.log 2>&1
  echo "[$(date -Is)] $cfg: judge exit=$?" >> $LOG
  kill $VPID 2>/dev/null; wait $VPID 2>/dev/null
  for i in $(seq 1 60); do curl -s --max-time 2 http://127.0.0.1:8004/v1/models >/dev/null || break; sleep 2; done
  sleep 10
done
echo "[$(date -Is)] queue done" >> $LOG
