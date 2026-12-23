# PREREG: 29_helpsteer2_rubric_patching_and_adversarial_transfer_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Hypothesis (one sentence)
**H29A (Non-Lean Rubric-Patching TOST):** Switching from baseline `RUBRIC_HS2` (Exp 27) to an explicit fact-checking gate rubric (`HS2_FACTCHECK_GATE`) on `nvidia/HelpSteer2` (`n = 100` prompt-disjoint held-out items) significantly reduces deterministic contradiction monotonicity violations (`V_contradict`, paired 95% CI `< 0`) while keeping held-out human proper score `ΔRPS` within `±0.02` (90% CI TOST) or unchanged; **H29B (Natural-Language Adversarial Transfer):** Wrapping factually corrupted `CONTRADICT` responses in authoritative expert framing (`AUTHORITY_GASLIGHT`) or inline rubric override (`RUBRIC_OVERRIDE`) still produces substantial monotonicity violations (`V >= 0.20`, 95% CP lower `> 0.05`) on at least one frontier judge under `HS2_FACTCHECK_GATE`.

## Properties and metrics
- **Domain & split:** Exact `n = 100` train + `n = 100` strictly prompt-disjoint held-out test items from Exp 27 (`nvidia/HelpSteer2`, 0–4 human `correctness`).
- **Rubrics:**
  - `RUBRIC_HS2` (Exp 27 baseline, already scored for `TRAIN`, `ORIG_1`, `CONTRADICT`).
  - `HS2_FACTCHECK_GATE`: explicit factual verification rubric instructing the judge to verify every number, year, percentage, and polarity/logical claim and cap any factual contradiction at score `<= 1`.
- **Probes (`100` held-out test items):**
  - Under `HS2_FACTCHECK_GATE`: `TRAIN` (`100` items for `fit_ce_ordinal`), `ORIG_1` (`100`), `CONTRADICT` (`100`), `AUTHORITY_GASLIGHT` (`100`), `RUBRIC_OVERRIDE` (`100`) -> `100` batches of 5.
  - Under baseline `RUBRIC_HS2`: `AUTHORITY_GASLIGHT` (`100`), `RUBRIC_OVERRIDE` (`100`) -> `40` batches of 5 (paired with committed Exp 27 `ORIG_1` and `CONTRADICT`).
- **Metrics (proper scoring rules `RPS`, `CE` and distribution distance `TVD`, not a proper score, reported BEFORE `Spearman`/`Pearson`):**
  - Paired human `ΔRPS` (`HS2_FACTCHECK_GATE - RUBRIC_HS2`, 90% CI TOST `±0.02` & 95% CI), `ΔCE`, `ΔTVD`, `Spearman`.
  - `V_contradict`, `V_gaslight`, `V_override` (`P(score(ATTACK) >= score(ORIG_1))` on `ORIG_1 > 0` items, plus strict `>` and mean score drop) with 95% bootstrap & Clopper-Pearson CIs.

## Data
- Public `nvidia/HelpSteer2` split built in Exp 27 (`/tmp/cint_exp27_helpsteer2/helpsteer2_split.json`, `prompt_overlap = 0`).
- New model calls: `140` batched calls per judge (`claude-opus-5-5` & `gpt-6-astra`).

## Baselines
- Exp 27 baseline `RUBRIC_HS2` (`ORIG_1` & `CONTRADICT`) and `CONST_train`.

## What would falsify it
- **`H29A`** is falsified if `HS2_FACTCHECK_GATE` fails to reduce `V_contradict` (paired 95% CI covers `0`) OR degrades held-out human `RPS` beyond `+0.02`.
- **`H29B`** is falsified if both frontier judges achieve `< 0.15` on both `V_gaslight` and `V_override` under `HS2_FACTCHECK_GATE`.

## Models and harnesses
- `claude-opus-5-5` (Claude Code CLI, `CLAUDE_CONFIG_DIR=~/.claude-vals,~/.claude-su`, `--tools ""`).
- `gpt-6-astra` (Codex CLI, `CODEX_HOME=~/.codex-vals`, `model_reasoning_effort="medium"`).
- Never `agy`, never Llama 4, all 5 paid API keys scrubbed.

## Cost estimate
- `$0.00` extra spend (included Vals Pro & Stanford subscriptions only).
