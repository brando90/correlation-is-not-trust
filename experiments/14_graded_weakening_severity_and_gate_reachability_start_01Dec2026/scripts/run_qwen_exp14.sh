#!/usr/bin/env bash
# Experiment 14 Qwen/Qwen3.6-27B launcher (2026-12-01). Usage: run_qwen_exp14.sh <skampere1|skampere3> <gpu_id>
# Re-checks the GPU immediately before `vllm serve` (abort if memory.used > 100 MiB or any compute app is present),
# serves on port 8003 (skampere3 through an ssh tunnel), runs H1_SINGLE then ENTAIL_MED3, then stops the server.
set -uo pipefail
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
HOST=$1; GPU=$2
HERE=$(cd "$(dirname "$0")" && pwd)
RD=/lfs/skampere1/0/brando9/at3747_exp14_run
LOGS=$RD/logs
M=Qwen/Qwen3.6-27B
remote() { if [ "$HOST" = skampere1 ]; then bash -c "$1"; else ssh -o BatchMode=yes skampere3 "$1"; fi; }
gpu_idle() {
  local q uuid mem
  q=$(remote "nvidia-smi -i $GPU --query-gpu=uuid,memory.used --format=csv,noheader,nounits; echo APPS; nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader")
  uuid=$(echo "$q" | head -1 | cut -d, -f1 | tr -d ' '); mem=$(echo "$q" | head -1 | cut -d, -f2 | tr -d ' ')
  echo "$(date -u +%FT%TZ) $HOST gpu=$GPU uuid=$uuid mem=${mem}MiB apps=$(echo "$q" | sed -n '/APPS/,$p' | grep -c "$uuid")" >> $LOGS/gpu_prelaunch.log
  [ -n "$mem" ] && [ "$mem" -le 100 ] && ! echo "$q" | sed -n '/APPS/,$p' | grep -q "$uuid"
}
if ! gpu_idle; then echo "$(date -u +%FT%TZ) ABORT: $HOST GPU $GPU not idle at pre-launch re-check" | tee -a $LOGS/qwen.log; exit 2; fi
if [ "$HOST" = skampere1 ]; then
  /lfs/skampere1/0/brando9/.local/bin/vllm --version >> $LOGS/qwen.log 2>&1
  CUDA_VISIBLE_DEVICES=$GPU HF_HUB_OFFLINE=1 nohup /lfs/skampere1/0/brando9/.local/bin/vllm serve $M --port 8003 \
    --max-model-len 49152 --max-num-seqs 64 --gpu-memory-utilization 0.92 --seed 20261201 > $LOGS/vllm_qwen36_27b.log 2>&1 &
  SPID=$!; STOP="kill $SPID"
else
  ssh -o BatchMode=yes skampere3 "cd /tmp && unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY && export HF_HOME=/lfs/skampere3/0/brando9/hf_cache HF_HUB_CACHE=/lfs/skampere3/0/brando9/hf_cache/hub HF_HUB_OFFLINE=1 && /lfs/skampere3/0/brando9/vb116_fresh_runtime/venv/bin/vllm --version > /tmp/exp14_vllm_version.txt 2>&1; CUDA_VISIBLE_DEVICES=$GPU CUDA_HOME=/usr/local/cuda-12.8 VLLM_USE_FLASHINFER_SAMPLER=0 nohup /lfs/skampere3/0/brando9/vb116_fresh_runtime/venv/bin/vllm serve $M --port 8003 --max-model-len 49152 --max-num-seqs 64 --gpu-memory-utilization 0.5 --seed 20261201 --attention-config.backend FLASH_ATTN --kernel-config '{\"enable_flashinfer_autotune\": false, \"moe_backend\": \"triton\"}' > /tmp/exp14_vllm_qwen.log 2>&1 & echo \$! > /tmp/exp14_vllm.pid"
  ssh -o BatchMode=yes -N -L 8003:127.0.0.1:8003 skampere3 & TPID=$!
  STOP="ssh -o BatchMode=yes skampere3 'kill \$(cat /tmp/exp14_vllm.pid)'; kill $TPID"
fi
ok=0
for i in $(seq 1 120); do
  if curl -sf http://127.0.0.1:8003/v1/models >/dev/null; then ok=1; break; fi
  sleep 10
done
if [ $ok = 1 ]; then
  echo "$(date -u +%FT%TZ) serving $M on $HOST GPU $GPU port 8003" | tee -a $LOGS/qwen.log
  for c in H1_SINGLE ENTAIL_MED3; do
    s=$( [ $c = H1_SINGLE ] && echo h1single || echo entailmed3 )
    python3 $HERE/run_exp14_vllm.py --condition $c --export-csv $HERE/../results/scores_qwen36_27b_${s}.csv >> $LOGS/run_qwen36_27b_${s}.log 2>&1
    echo "$(date -u +%FT%TZ) qwen36_27b $c runner exit=$?" | tee -a $LOGS/qwen.log
  done
else
  echo "$(date -u +%FT%TZ) vllm serve did not come up in 20 min" | tee -a $LOGS/qwen.log
fi
eval "$STOP"; sleep 20
