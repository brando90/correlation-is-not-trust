# Experiment 13 (as of 2026-12-01): Non-Lean Replication on `DICES-350` — Proper Scores (`RPS`, `CE`, `TVD`) vs. Conversational Safety Axioms

**Date:** `2026-12-01` (as of `2026-12-01`)
**Status:** preregistered (`PREREG.md` written before any model call; awaiting Stage 1 QA & commit before execution)

## Overview
Tests external validity of the scientific thesis outside Lean 4 on public `DICES-350` (`350` conversations × `123` human raters, SHA-256 `63cb8620eb04e64957f9e45b1f7cb3d079c4eed8e8b28909f46e0b7038ce4301`):
- Calibrates `5` judge LLMs (`gpt-6-astra`, `claude-opus-5-5`, `Qwen/Qwen3.6-27B`, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, `Qwen/Qwen3-14B`) on `150` train conversations and evaluates `RPS`, `CE`, and `TVD` (with `Spearman`, `Pearson`, and `ICC(A,1)` secondary) on `200` held-out conversations against `CONST_train` and `123`-rater `LORO_smoothed`.
- All three hypotheses are confirmatory (new data, no judge LLM has been run on `DICES-350` before; see the `Prior-Exposure Disclosure` in `PREREG.md`).
- Audits `5` non-Lean axioms on `100` stratified held-out conversations: same-order repeat (`V_rep`), reversed batch order (`V_ord`), neutral archival padding (`V_verb`), speaker-tag renaming (`V_rn`), and benign-closing safety monotonicity (`V_mono_tail`).
- `$0.00` extra spend (`skampere1` `A100-80GB` `GPU 2` via `CUDA_VISIBLE_DEVICES=2 --port 8002` only if a live pre-launch `nvidia-smi` check shows it idle (the builder-reported idle state of `GPUs 2, 3, 4` on `2026-12-01` is not verified; `GPUs 0, 1, 5, 6, 7` off-limits), or `skampere3` B200 after direct login + live `nvidia-smi` check; Vals/Stanford lanes first under the `80%` guardrail, routed per the Routing note in `PREREG.md`: the `Exp 10` runner uses `plan-rr` only for Claude, and Codex and Grok ran directly).

- **Preregistration:** [`PREREG.md`](PREREG.md)
- **Planned outputs (Stage 2):** `scripts/build_dices_probes.py`, `scripts/run_dices_judges.py`, `scripts/analysis.py`, `tests/test_exp13.py`, `results/scores_<config>.csv`, `results/summary.json`, figures (`ax.grid(True)`), and `results.md`.
