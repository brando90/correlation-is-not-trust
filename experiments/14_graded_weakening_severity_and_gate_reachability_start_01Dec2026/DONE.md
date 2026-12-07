# DONE 14 (2026-12-01; final 2026-12-07): graded weakening severity and `Gate_all` reachability

**As of:** 2026-12-07. **Model and harness:** `Qwen/Qwen3.6-27B` (local vLLM `0.21.0`), `gpt-6-astra` (`medium`; Codex CLI direct) and `claude-opus-5-5` (Claude Code CLI via `plan-rr --experiment`); analysis by Claude Opus 5.5 in the Claude Code CLI (ub9sc assistant for Brando Miranda). Extra spend `$0.00`.

## Complete
- All six configurations (3 judges x `H1_SINGLE` and `ENTAIL_MED3`) are complete: `414/414` items, `106/106` and `318/318` calls, `0` failed calls.
- `scripts/analysis.py`, `collect_run_metadata.py`, `render_tables.py`, `splice_tables.py` rerun 2026-12-07 on the complete data; `15` tests pass.
- Verdicts: `H14-gate-reachable` **SUPPORTED** (all three `ENTAIL_MED3` configurations pass `Gate_all` and beat `CONST_train`; matched `H1_SINGLE` fails under `>=` for all three); `H14-nonceiling-weak` **SUPPORTED** (Qwen and astra `H1_SINGLE`; descriptive replication).
