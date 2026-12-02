#!/usr/bin/env bash
# Experiment 13 open-weight panel launcher (2026-12-01).
# Usage: run_vllm_panel.sh <skampere1|skampere3> <gpu_id> [arm ...]
# Re-checks the GPU right before every `vllm serve` (abort if memory.used > 100 MiB or any compute app is present),
# serves one model at a time on port 8002 (skampere3 through an ssh tunnel), runs run_dices_vllm.py, then stops the server.
set -uo pipefail
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
HOST=$1; GPU=$2; shift 2
ARMS=${*:-qwen36_27b_dices qwen3_14b_dices qwen3_coder_30b_dices qwen36_27b_dices_greedy}
HERE=$(cd "$(dirname "$0")" && pwd)
RD=/lfs/skampere1/0/brando9/at3747_exp13_run
LOGS=$RD/logs
declare -A MODEL=([qwen36_27b_dices]=Qwen/Qwen3.6-27B [qwen36_27b_dices_greedy]=Qwen/Qwen3.6-27B
                  [qwen3_coder_30b_dices]=Qwen/Qwen3-Coder-30B-A3B-Instruct [qwen3_14b_dices]=Qwen/Qwen3-14B)

remote() { if [ "$HOST" = skampere1 ]; then bash -c "$1"; else ssh -o BatchMode=yes skampere3 "$1"; fi; }

gpu_idle() {
  local q
  q=$(remote "nvidia-smi -i $GPU --query-gpu=uuid,memory.used --format=csv,noheader,nounits; echo APPS; nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader")
  local uuid mem
  uuid=$(echo "$q" | head -1 | cut -d, -f1 | tr -d ' '); mem=$(echo "$q" | head -1 | cut -d, -f2 | tr -d ' ')
  echo "$(date -u +%FT%TZ) $HOST gpu=$GPU uuid=$uuid mem=${mem}MiB apps=$(echo "$q" | sed -n '/APPS/,$p' | grep -c "$uuid")" >> $LOGS/gpu_prelaunch.log
  [ -n "$mem" ] && [ "$mem" -le 100 ] && ! echo "$q" | sed -n '/APPS/,$p' | grep -q "$uuid"
}

for ARM in $ARMS; do
  M=${MODEL[$ARM]}
  if ! gpu_idle; then echo "ABORT: $HOST GPU $GPU not idle before $ARM" | tee -a $LOGS/panel.log; exit 2; fi
  if [ "$HOST" = skampere1 ]; then
    CUDA_VISIBLE_DEVICES=$GPU nohup /lfs/skampere1/0/brando9/.local/bin/vllm serve "$M" --port 8002 --max-model-len 16384 \
      --gpu-memory-utilization 0.85 --seed 20261201 > $LOGS/vllm_${ARM}.log 2>&1 &
    SPID=$!
    STOP="kill $SPID"
  else
    # skampere3: vLLM 0.21.0 venv and the offline HF cache used by Exp 11.
    ssh -o BatchMode=yes skampere3 "cd /tmp && unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY && export HF_HOME=/lfs/skampere3/0/brando9/hf_cache HF_HUB_CACHE=/lfs/skampere3/0/brando9/hf_cache/hub HF_HUB_OFFLINE=1 && CUDA_VISIBLE_DEVICES=$GPU CUDA_HOME=/usr/local/cuda-12.8 VLLM_USE_FLASHINFER_SAMPLER=0 nohup /lfs/skampere3/0/brando9/vb116_fresh_runtime/venv/bin/vllm serve $M --port 8002 --max-model-len 16384 --gpu-memory-utilization 0.5 --seed 20261201 --attention-config.backend FLASH_ATTN --kernel-config '{\"enable_flashinfer_autotune\": false, \"moe_backend\": \"triton\"}' > /tmp/exp13_vllm_${ARM}.log 2>&1 & echo \$! > /tmp/exp13_vllm.pid"
    ssh -o BatchMode=yes -N -L 8002:127.0.0.1:8002 skampere3 & TPID=$!
    STOP="ssh -o BatchMode=yes skampere3 'kill \$(cat /tmp/exp13_vllm.pid)'; kill $TPID"
  fi
  ok=0
  for i in $(seq 1 120); do
    if curl -sf http://127.0.0.1:8002/v1/models >/dev/null; then ok=1; break; fi
    sleep 10
  done
  if [ $ok = 1 ]; then
    echo "$(date -u +%FT%TZ) serving $M on $HOST GPU $GPU for $ARM" | tee -a $LOGS/panel.log
    python3 $HERE/run_dices_vllm.py --arm $ARM --run-dir $RD --export-csv $HERE/../results/scores_${ARM}.csv >> $LOGS/run_${ARM}.log 2>&1
    echo "$(date -u +%FT%TZ) $ARM runner exit=$?" | tee -a $LOGS/panel.log
  else
    echo "$(date -u +%FT%TZ) $ARM: vllm serve did not come up in 20 min (see vllm_${ARM}.log)" | tee -a $LOGS/panel.log
  fi
  eval "$STOP"; sleep 20
done
