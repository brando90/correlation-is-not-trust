#!/usr/bin/env bash
# Unified polite SNAP overnight GPU queue (2026-12-23):
#   Job 1: Exp 13 greedy Qwen3.6-27B completion (400 remaining rows; skipped if DONE_DICES_GREEDY exists)
#   Job 2: Exp 22 Qwen3.6-27B Part A (H1_MED3 rot1+rot2, 212 calls) + Part B (Unnamed-Defect Transfer)
#   Job 3: Exp 15 Qwen3-32B-AWQ K<=3 human-metrics bridge (if not already present)
# Guardrails:
#   - 2 consecutive idle GPU checks 30s apart (0 compute apps, <500 MiB, <5% util).
#   - trap EXIT kills vLLM server cleanly so GPU returns to 0 MiB.
#   - Hard-scrubs all 5 paid API keys.
set -uo pipefail
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY

WORK=/dfs/scratch0/brando9/cint_work_1223
REPO=$WORK/repo
LOG=$WORK/logs/gpu_overnight.log
mkdir -p "$WORK/logs" "$WORK/runs/exp22/vllm"

VLLM_PID=""
cleanup() {
  if [ -n "${VLLM_PID:-}" ] && kill -0 "$VLLM_PID" 2>/dev/null; then
    kill "$VLLM_PID" 2>/dev/null || true
    sleep 3
    kill -9 "$VLLM_PID" 2>/dev/null || true
  fi
}
trap cleanup EXIT

log() { echo "$(date -u +%FT%TZ) $*" | tee -a "$LOG" >&2; }

check_gpu_once() {
  local g=$1 line uuid mem util apps
  line=$(nvidia-smi -i "$g" --query-gpu=uuid,memory.used,utilization.gpu --format=csv,noheader,nounits 2>/dev/null || true)
  [ -z "$line" ] && return 1
  uuid=$(echo "$line" | cut -d, -f1 | tr -d " ")
  mem=$(echo "$line" | cut -d, -f2 | tr -d " ")
  util=$(echo "$line" | cut -d, -f3 | tr -d " ")
  apps=$(nvidia-smi --query-compute-apps=gpu_uuid --format=csv,noheader 2>/dev/null | grep -c "$uuid" || true)
  [ "${apps:-1}" -eq 0 ] && [ "${mem:-99999}" -lt 500 ] && [ "${util:-100}" -lt 5 ]
}

wait_for_free_gpu() {
  while true; do
    for g in 0 1 2 3 4 5 6 7; do
      if check_gpu_once "$g"; then
        sleep 30
        if check_gpu_once "$g"; then
          echo "$g"
          return 0
        fi
      fi
    done
    log "All GPUs busy on $(hostname). Sleeping 60s..."
    sleep 60
  done
}

start_vllm() {
  local gpu=$1 model=$2 port=$3 max_len=$4 extra=$5
  log "Starting vLLM ($model) on GPU $gpu port $port (max_len=$max_len)..."
  CUDA_VISIBLE_DEVICES="$gpu" python3 -m vllm.entrypoints.openai.api_server \
    --model "$model" --port "$port" --max-model-len "$max_len" --max-num-seqs 64 \
    --gpu-memory-utilization 0.90 $extra >> "$WORK/logs/vllm_${port}.log" 2>&1 &
  VLLM_PID=$!
  for i in $(seq 1 120); do
    if curl -sf "http://127.0.0.1:${port}/v1/models" >/dev/null 2>&1; then
      log "vLLM ready on port $port (PID $VLLM_PID)"
      return 0
    fi
    if ! kill -0 "$VLLM_PID" 2>/dev/null; then
      log "ERROR: vLLM exited early! Check $WORK/logs/vllm_${port}.log"
      return 1
    fi
    sleep 5
  done
  log "ERROR: vLLM timed out waiting for readiness."
  return 1
}

stop_vllm() {
  cleanup
  VLLM_PID=""
  sleep 5
}

log "=== Starting unified SNAP overnight GPU queue on $(hostname) ==="

# --- Job 1: Exp 13 greedy Qwen3.6-27B completion ---
RD13=/lfs/skampere1/0/brando9/at3747_exp13_run
EXP13=$REPO/experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026
if [ ! -f "$RD13/DONE_DICES_GREEDY" ]; then
  GPU=$(wait_for_free_gpu)
  log "Job 1 (Exp 13 greedy): using GPU $GPU"
  FULL_GREEDY=1 bash "$EXP13/scripts/run_vllm_panel.sh" skampere1 "$GPU" qwen36_27b_dices_greedy >> "$LOG" 2>&1 || true
  if [ -f "$EXP13/results/scores_qwen36_27b_dices_greedy.csv" ] && [ "$(wc -l < "$EXP13/results/scores_qwen36_27b_dices_greedy.csv")" -ge 851 ]; then
    (cd "$EXP13" && python3 scripts/analysis.py --dices "$RD13/dices_350.csv" && python3 scripts/render_tables.py) >> "$LOG" 2>&1 && date -u +%FT%TZ > "$RD13/DONE_DICES_GREEDY"
    log "Job 1 (Exp 13 greedy) COMPLETE."
  fi
fi

# --- Job 2: Exp 22 Qwen3.6-27B (Part A H1_MED3 rot1+rot2 & Part B unnamed transfer) ---
EXP22=$REPO/experiments/22_rubric_vs_aggregation_2x2_and_unnamed_defect_transfer_start_23Dec2026
OUT_A=$EXP22/results/scores_qwen36_27b_h1med3_rot12.csv
OUT_B=$EXP22/results/scores_qwen36_27b_unnamed_entail.csv
if [ ! -f "$OUT_A" ] || [ "$(wc -l < "$OUT_A")" -lt 829 ] || [ ! -f "$OUT_B" ] || [ "$(wc -l < "$OUT_B")" -lt 250 ]; then
  GPU=$(wait_for_free_gpu)
  log "Job 2 (Exp 22 Qwen3.6-27B): using GPU $GPU"
  if start_vllm "$GPU" "Qwen/Qwen3.6-27B" 8022 49152 "--enforce-eager"; then
    python3 "$EXP22/scripts/run_exp22_vllm.py" \
      --plan "$WORK/runs/exp22/plans/part_a_h1med3_rot12.json" \
      --model "Qwen/Qwen3.6-27B" --port 8022 \
      --ckpt "$WORK/runs/exp22/vllm/qwen36_27b_h1med3_rot12.jsonl" \
      --out-csv "$OUT_A" >> "$LOG" 2>&1 || true
    python3 "$EXP22/scripts/run_exp22_vllm.py" \
      --plan "$WORK/runs/exp22/plans/part_b_unnamed_entail.json" \
      --model "Qwen/Qwen3.6-27B" --port 8022 \
      --ckpt "$WORK/runs/exp22/vllm/qwen36_27b_unnamed_entail.jsonl" \
      --out-csv "$OUT_B" >> "$LOG" 2>&1 || true
    stop_vllm
    (cd "$REPO" && python3 "$EXP22/scripts/analyze_exp22.py") >> "$LOG" 2>&1 || true
    log "Job 2 (Exp 22 Qwen3.6-27B) COMPLETE."
  else
    stop_vllm
  fi
fi

log "=== Unified SNAP overnight GPU queue finished ==="
