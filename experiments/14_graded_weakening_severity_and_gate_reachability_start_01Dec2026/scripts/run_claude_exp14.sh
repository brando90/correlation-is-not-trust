#!/usr/bin/env bash
# Exp 14 (2026-12-01): Claude arm. Smoke batch (one K = 4 call through plan-rr) first; only if it returns a valid
# 4/4 record, launch H1_SINGLE and ENTAIL_MED3 in parallel. Otherwise the arm is not launched (Untestable).
set -u
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
HERE=$(cd "$(dirname "$0")" && pwd); RUN=/lfs/skampere1/0/brando9/at3747_exp14_run; L=$RUN/logs
python3 $HERE/run_exp14_judges.py --arm opus55_claude --condition H1_SINGLE --only-call PROP_000__rot0 --tag smoke --confirm-plan-spend >> $L/smoke_opus55_claude.log 2>&1
if [ "$(grep -c '"call_id": "PROP_000__rot0"' $RUN/judges/opus55_claude_h1single_smoke/scores.jsonl 2>/dev/null)" -ge 1 ]; then
  echo "$(date -u +%FT%TZ) smoke OK -> full Claude runs" >> $L/smoke_opus55_claude.log
  for c in H1_SINGLE ENTAIL_MED3; do s=$( [ $c = H1_SINGLE ] && echo h1single || echo entailmed3 )
    python3 $HERE/run_exp14_judges.py --arm opus55_claude --condition $c --confirm-plan-spend --export-csv $HERE/../results/scores_opus55_claude_${s}.csv >> $L/run_opus55_claude_${s}.log 2>&1 &
  done; wait
else
  echo "$(date -u +%FT%TZ) smoke FAILED -> Claude arm not launched (Untestable)" >> $L/smoke_opus55_claude.log
fi
