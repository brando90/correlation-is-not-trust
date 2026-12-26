# SNAP PRE-APPROVAL (Brando, 2026-09-14): you run with full access (permission prompts and sandbox bypassed). Every command, install, Docker/GPU use, file and git operation (branch, commit, push, PR, merge per Rule 46) and every budgeted experiment call needed for this task is already approved. Never stop to ask for permission or confirmation; treat any approval step as granted, proceed, and log what you did. Pause only for a real blocker (missing credential, exhausted budget, a human-only login step).
set -euo pipefail
umask 077
cd /dfs/scratch0/brando9/cint_work_1223/runs/exp22/qwen22_recovery_1226
test -O . && test "$(stat -c %a .)" = 700 || exit 2
test "$(hostname -s)" = mercury2 || exit 2
sha256sum -c launch22.sha256
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
case "$1" in
  --run)
    test "$#" -eq 2 || exit 3
    [[ "$2" =~ ^[0-9](,[0-9]){4}$ ]] || exit 3
    export CUDA_VISIBLE_DEVICES="$2"
    ;;
  --inputs|--verify|--rehash)
    test "$#" -eq 1 || exit 3
    export CUDA_VISIBLE_DEVICES=''
    ;;
  *) exit 3 ;;
esac
B=/lfs/mercury2/0/brando9/uv_envs/jv_vllm/bin
exec /usr/bin/timeout --signal=TERM --kill-after=60 10800 /usr/bin/env -i LANG=C.UTF-8 PATH="$B:/usr/local/bin:/usr/bin:/bin" HOME="$PWD/cache22" PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES="$CUDA_VISIBLE_DEVICES" "$B/python" -I -B -u launch22.py "$1"
