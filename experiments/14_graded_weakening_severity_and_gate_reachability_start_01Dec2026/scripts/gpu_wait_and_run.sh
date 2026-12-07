#!/usr/bin/env bash
# Exp 14 (2026-12-01): poll skampere1 + skampere3 every 5 min until DEADLINE (UTC epoch); on the first idle GPU
# (memory.used <= 100 MiB and no compute app) hand off to run_qwen_exp14.sh, which re-checks before launch.
set -u
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
HERE=$(cd "$(dirname "$0")" && pwd)
RUN=/lfs/skampere1/0/brando9/at3747_exp14_run
DEADLINE=${DEADLINE:?set DEADLINE epoch}
while [ "$(date +%s)" -lt "$DEADLINE" ]; do
  rm -f $RUN/logs/gpu_idle_found
  POLLS=1 $HERE/gpu_poll.sh
  if [ -f $RUN/logs/gpu_idle_found ]; then
    read -r ts host gpu < $RUN/logs/gpu_idle_found
    echo "$(date -u +%FT%TZ) idle candidate $host GPU $gpu -> launcher" >> $RUN/logs/gpu_poll.log
    if $HERE/run_qwen_exp14.sh "$host" "$gpu"; then echo "$(date -u +%FT%TZ) launcher finished" >> $RUN/logs/gpu_poll.log; exit 0; fi
    echo "$(date -u +%FT%TZ) launcher aborted (rc=$?); continue polling" >> $RUN/logs/gpu_poll.log
  fi
  sleep 300
done
echo "$(date -u +%FT%TZ) DEADLINE reached: no idle GPU launched Qwen" >> $RUN/logs/gpu_poll.log
