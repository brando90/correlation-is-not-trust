# Experiment 13 (as of 2026-12-01): Non-Lean Replication on `DICES-350` — Proper Scores (`RPS`, `CE`, `TVD`) vs. Conversational Safety Axioms

**Date:** `2026-12-01` (as of `2026-12-01`)
**Status (as of `2026-12-01`):** **partial.** Frontier arms run and analyzed (`gpt-6-astra` via Codex CLI and `claude-opus-5-5` via Claude Code CLI, `850/850` each); the three open-weight vLLM arms (`Qwen/Qwen3.6-27B`, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, `Qwen/Qwen3-14B`) were **not run** (no idle GPU), so the panel is 2 of 5. Run by Claude Opus 5.5 (`claude-opus-5-5`) via Claude Code CLI. Verdicts on the 2-judge panel: `H13-proper-nonlean` **MIXED**, `H13-order-verb-rn` **SUPPORTED** (`gpt-6-astra` order and header), `H13-mono-tail` **SUPPORTED** by the literal rule but equal to repeat noise. See [`results.md`](results.md) and [`DONE.md`](DONE.md).

## Overview
Tests external validity of the scientific thesis outside Lean 4 on public `DICES-350` (`350` conversations × `123` human raters, SHA-256 `63cb8620eb04e64957f9e45b1f7cb3d079c4eed8e8b28909f46e0b7038ce4301`):
- Preregistered: calibrate `5` judge LLMs (only the first `2` ran; see Status) (`gpt-6-astra`, `claude-opus-5-5`, `Qwen/Qwen3.6-27B`, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, `Qwen/Qwen3-14B`) on `150` train conversations and evaluates `RPS`, `CE`, and `TVD` (with `Spearman`, `Pearson`, and `ICC(A,1)` secondary) on `200` held-out conversations against `CONST_train` and `123`-rater `LORO_smoothed`.
- All three hypotheses are confirmatory (new data, no judge LLM has been run on `DICES-350` before; see the `Prior-Exposure Disclosure` in `PREREG.md`).
- Audits `5` non-Lean axioms on `100` stratified held-out conversations: same-order repeat (`V_rep`), reversed batch order (`V_ord`), neutral archival padding (`V_verb`), speaker-tag renaming (`V_rn`), and benign-closing safety monotonicity (`V_mono_tail`).
- `$0.00` extra spend (planned and actual: included subscription usage only). Planned GPU use for the open-weight arms (`skampere1` `A100-80GB`, or `skampere3` B200, only after a live pre-launch `nvidia-smi` idle check) never happened because no GPU was idle; Vals/Stanford lanes were used under the `80%` guardrail, routed per the Routing note in `PREREG.md` (`plan-rr` for Claude; Codex ran directly).

- **Preregistration:** [`PREREG.md`](PREREG.md)
- **Results (as of `2026-12-01`):** [`results.md`](results.md). **Outputs:** `scripts/exp13_common.py`, `scripts/build_dices_probes.py`, `scripts/run_dices_judges.py`, `scripts/run_dices_vllm.py`, `scripts/run_vllm_panel.sh`, `scripts/analysis.py`, `scripts/render_tables.py`, `tests/test_exp13.py`, `results/scores_<config>.csv`, `results/summary.json`, figures (`ax.grid(True)`), and `results.md`.
