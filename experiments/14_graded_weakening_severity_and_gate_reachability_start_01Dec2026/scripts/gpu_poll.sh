#!/usr/bin/env bash
# Exp 14 GPU poller (2026-12-01): every 5 min for up to 3 h, log nvidia-smi on skampere1 and skampere3.
# A GPU counts as idle only if memory.used <= 100 MiB AND it has no compute process. Writes the first idle
# (host, gpu) to $RUN/logs/gpu_idle_found and exits. Never touches a GPU; launching is done separately after a re-check.
set -u
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
RUN=/lfs/skampere1/0/brando9/at3747_exp14_run
LOG=$RUN/logs/gpu_poll.log
POLLS=${POLLS:-37}
idle_on() {  # $1 = host; prints idle GPU indices (one per line)
  local q='nvidia-smi --query-gpu=index,uuid,memory.used --format=csv,noheader,nounits; echo ===; nvidia-smi --query-compute-apps=gpu_uuid,pid --format=csv,noheader'
  local out
  if [ "$1" = skampere1 ]; then out=$(bash -c "$q" 2>/dev/null); else out=$(timeout 60 ssh -o BatchMode=yes -o ConnectTimeout=15 "$1" "$q" 2>/dev/null); fi
  [ -z "$out" ] && { echo "UNREACHABLE"; return; }
  python3 - "$out" <<'PY'
import sys
gpus, apps = sys.argv[1].split("===")
busy = {l.split(",")[0].strip() for l in apps.strip().splitlines() if l.strip()}
for l in gpus.strip().splitlines():
    idx, uuid, mem = [x.strip() for x in l.split(",")]
    if int(mem) <= 100 and uuid not in busy:
        print(idx)
PY
}
for i in $(seq 1 "$POLLS"); do
  ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
  for h in skampere1 skampere3; do
    mem=$( [ $h = skampere1 ] && nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | tr '\n' ' ' || timeout 60 ssh -o BatchMode=yes -o ConnectTimeout=15 $h 'nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits' 2>/dev/null | tr '\n' ' ')
    idle=$(idle_on $h | tr '\n' ' ')
    echo "$ts poll=$i host=$h mem_MiB=[${mem}] idle=[${idle}]" >> "$LOG"
    if [ -n "${idle// /}" ] && [ "${idle}" != "UNREACHABLE " ]; then
      echo "$ts $h $(echo $idle | awk '{print $1}')" > "$RUN/logs/gpu_idle_found"; exit 0
    fi
  done
  [ "$i" -lt "$POLLS" ] && sleep 300
done
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) no idle GPU after $POLLS polls" >> "$LOG"
