#!/usr/bin/env bash
# Exp 19 per-host queue. Usage: run_queue.sh <B200|A100|H200> cfg1 cfg2 ...
# For each config: wait for a GPU idle on 2 checks 30 s apart (never a busy GPU), serve with vLLM, run, stop.
set -uo pipefail
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
KIND=$1; shift
H=$(hostname -s)
BASE=/lfs/$H/0/brando9/cint_exp19
SCRIPTS=$(cd "$(dirname "$0")" && pwd)
VLLM=/lfs/$H/0/brando9/.local/bin/vllm
PROBES=$BASE/probes_exp10.jsonl
RB=$BASE/reward-bench
LOG=$BASE/queue.log
mkdir -p $BASE/out $BASE/logs
declare -A MODEL=( [qwen36_27b]=Qwen/Qwen3.6-27B [qwen3_coder_30b]=Qwen/Qwen3-Coder-30B-A3B-Instruct [qwen3_14b]=Qwen/Qwen3-14B [qwen35_9b]=Qwen/Qwen3.5-9B [qwen25_7b]=Qwen/Qwen2.5-7B-Instruct [phi4_14b]=microsoft/phi-4 [qwen3_32b_awq]=Qwen/Qwen3-32B-AWQ )
idle() { python3 - <<'PY'
import subprocess
rows = subprocess.check_output(["nvidia-smi","--query-gpu=index,uuid,memory.used","--format=csv,noheader,nounits"],text=True).splitlines()
busy = set(subprocess.check_output(["nvidia-smi","--query-compute-apps=gpu_uuid","--format=csv,noheader"],text=True).split())
print(" ".join(r.split(",")[0].strip() for r in rows if float(r.split(",")[2]) <= 100 and r.split(",")[1].strip() not in busy))
PY
}
for cfg in "$@"; do
  model=${MODEL[$cfg]}
  [[ -f $BASE/out/DONE_$cfg ]] && continue
  /lfs/$H/0/brando9/.local/bin/hf download "$model" > $BASE/logs/dl_$cfg.log 2>&1 || echo "[$(date -Is)] $cfg download failed" >> $LOG
  GPU=""
  for i in $(seq 1 200); do
    a=$(idle); sleep 30; b=$(idle)
    both=$(comm -12 <(tr ' ' '\n' <<<"$a" | sed '/^$/d' | sort) <(tr ' ' '\n' <<<"$b" | sed '/^$/d' | sort) | tail -1)
    [[ -n "$both" ]] && { GPU=$both; break; }
    echo "[$(date -Is)] $cfg: no GPU idle on 2 checks (try $i/200)" >> $LOG; sleep 240
  done
  [[ -z "$GPU" ]] && { echo "[$(date -Is)] $cfg: BLOCKED no idle GPU" >> $LOG; continue; }
  LEN=32768; EXTRA=""
  [[ $cfg == phi4_14b ]] && LEN=16384
  if [[ $KIND == B200 ]]; then
    export CUDA_HOME=/usr/local/cuda-12.8 VLLM_USE_FLASHINFER_SAMPLER=0
    [[ $cfg != phi4_14b ]] && LEN=65536
    EXTRA="--attention-config.backend FLASH_ATTN --enforce-eager"
    KC='{"enable_flashinfer_autotune": false, "moe_backend": "triton"}'
  fi
  echo "[$(date -Is)] $cfg: launching $model on GPU $GPU ($KIND)" >> $LOG
  if [[ $KIND == B200 ]]; then
    CUDA_VISIBLE_DEVICES=$GPU $VLLM serve "$model" --port 8019 --max-model-len $LEN $EXTRA --kernel-config "$KC" > $BASE/logs/vllm_$cfg.log 2>&1 &
  else
    CUDA_VISIBLE_DEVICES=$GPU $VLLM serve "$model" --port 8019 --max-model-len $LEN > $BASE/logs/vllm_$cfg.log 2>&1 &
  fi
  VPID=$!; ok=0
  for i in $(seq 1 360); do
    kill -0 $VPID 2>/dev/null || break
    [[ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 http://127.0.0.1:8019/v1/models)" == "200" ]] && { ok=1; break; }
    sleep 5
  done
  if [[ $ok != 1 ]]; then echo "[$(date -Is)] $cfg: vLLM failed to start" >> $LOG; kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; continue; fi
  python3 $SCRIPTS/run_pairwise_vllm.py --config $cfg --probes $PROBES --rb-dir $RB --out $BASE/out --port 8019 > $BASE/logs/run_$cfg.log 2>&1
  rc=$?; echo "[$(date -Is)] $cfg: run exit=$rc" >> $LOG
  [[ $rc == 0 ]] && echo "$GPU $KIND $(date -Is)" > $BASE/out/DONE_$cfg
  kill $VPID 2>/dev/null; wait $VPID 2>/dev/null; sleep 15
done
echo "[$(date -Is)] queue done" >> $LOG
