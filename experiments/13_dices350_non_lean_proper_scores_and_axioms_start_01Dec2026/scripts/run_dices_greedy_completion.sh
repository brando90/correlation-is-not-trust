#!/usr/bin/env bash
# Polite SNAP GPU queue for Exp 13 greedy Qwen3.6-27B completion (400 remaining rows: R2, VERB, RN, MONO_TAIL).
# Requires 2 consecutive idle GPU checks 30s apart (0 compute apps, <500 MiB, <5% util).
set -uo pipefail
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY

RD=/lfs/skampere1/0/brando9/at3747_exp13_run
REPO=/lfs/skampere1/0/brando9/cint_exp18/correlation-is-not-trust
EXP13=$REPO/experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026
LOG=$RD/logs/dices_greedy_completion.log
DONE=$RD/DONE_DICES_GREEDY
mkdir -p "$RD/logs"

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

find_confirmed_free_gpu() {
  for g in 0 1 2 3 4 5 6 7; do
    if check_gpu_once "$g"; then
      sleep 30
      if check_gpu_once "$g"; then
        echo "$g"
        return 0
      fi
    fi
  done
  return 1
}

log "=== Starting Exp 13 greedy Qwen3.6-27B completion queue (PID $$) ==="
while true; do
  if [ -f "$EXP13/results/scores_qwen36_27b_dices_greedy.csv" ] && [ "$(wc -l < "$EXP13/results/scores_qwen36_27b_dices_greedy.csv")" -ge 851 ]; then
    log "Greedy CSV already has 850 rows! Running analysis.py and render_tables.py..."
    (cd "$EXP13" && python3 scripts/analysis.py --dices "$RD/dices_350.csv" && python3 scripts/render_tables.py) >> "$LOG" 2>&1
    rc=$?
    [ "$rc" -eq 0 ] && date -u +%FT%TZ > "$DONE" && log "Wrote $DONE." && exit 0
    exit "$rc"
  fi
  GPU=$(find_confirmed_free_gpu || true)
  if [ -n "$GPU" ]; then
    log "Launching greedy completion on skampere1 GPU $GPU..."
    FULL_GREEDY=1 bash "$EXP13/scripts/run_vllm_panel.sh" skampere1 "$GPU" qwen36_27b_dices_greedy >> "$LOG" 2>&1
    log "run_vllm_panel.sh exited with code $?"
  else
    log "No free GPU. Sleeping 60s..."
    sleep 60
  fi
done
