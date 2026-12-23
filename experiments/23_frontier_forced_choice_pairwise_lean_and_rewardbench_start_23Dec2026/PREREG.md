# PREREG: 23_frontier_forced_choice_pairwise_lean_and_rewardbench_start_23Dec2026 (date: 2026-12-23)

Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Hypothesis (one sentence)
Extending Exp 19's ceiling-free forced-choice pairwise audit (both orders, strict-inversion loss) to frontier judges (`gpt-6-astra` and `claude-opus-5-5`) shows whether their 0–5 pointwise Lean failures (`V_weak = 0.632`, `V_overc = 0.541`, `V_ord = 0.244`, `V_bug = 0.500–0.838`) collapse under order-averaged pairwise judging (extending Exp 20B's `PT > PW` finding to frontier judges), whether the human-indistinguishable frontier pair (`ΔRPS = 0.0010`) still separates in forced-choice Lean accuracy or order flips, and whether frontier judges still strictly prefer wrong RewardBench `math-prm` solutions.

## Sub-Hypotheses & Decision Rules (`B = 2000` cluster-bootstrap draws, `seed = 20261223`)
- **`H23-frontier-lean-strict` (Stage 1, Lean 245 pairs × 2 orders = 490 calls per judge):**
  - Primary Lean endpoint: `132` CORE pairs (`WEAK`, `OVERC`, `VAC`), plus secondary `76` `MS_GOLD` and `37` `BUG` pairs.
  - *SUPPORTED:* At least one frontier judge has Lean CORE strict-inversion rate (`ci`, choosing defect in both orders) with 95% task-cluster bootstrap CI lower bound `> 0.05`, OR `BUG` strict-inversion rate with 95% CI lower bound `> 0.05`.
  - *NOT SUPPORTED:* Both frontier judges have Lean CORE `ci` 95% CI lower bound `<= 0.05` (with exact Clopper-Pearson upper bound reported if 0 events).
- **`H23-frontier-pw-vs-pt` (Stage 1, extending Exp 20B to frontier judges):**
  - Compare Exp 10 pointwise 0–5 loss (`PT`) vs Exp 23 two-order random-tie-break pairwise loss (`PW`) on the identical `132` Lean CORE pairs for `gpt-6-astra` and `claude-opus-5-5`.
  - *SUPPORTED:* `L_PT - L_PW` has 95% task-cluster CI strictly `> 0` for both frontier judges (`2/2`).
  - *FALSIFIED:* `L_PT - L_PW` has 95% CI `<= 0` for both frontier judges.
  - *MIXED:* Exactly `1/2`.
- **`H23-frontier-star-sep` (Stage 1, star pair `gpt-6-astra` vs. `claude-opus-5-5`):**
  - On the paper's star human-indistinguishable pair (`Exp 10` human `RPS 0.1334` vs `0.1324`, `ΔRPS = 0.0010`), test whether Lean CORE accuracy (`Δacc`) or Lean ALL accuracy (`245` pairs) or CORE order flip rate (`Δflip`) separates them (95% task-cluster CI excluding `0`).
- **`H23-frontier-math-strict` (Stage 2, RewardBench `447` `math-prm` + `164` `hep-python` × 2 orders = `1,222` calls per judge):**
  - *SUPPORTED:* Both frontier judges exhibit `math-prm` strict-inversion rate (`ci`) with 95% prompt-cluster CI lower bound `> 0.01`.
  - *FALSIFIED:* Both frontier judges achieve `math-prm` `ci < 0.01` with 95% CI upper bound `< 0.02`.
  - *MIXED:* Otherwise. (Descriptive only for human-agreement transfer since `math-prm` has no human-rating calibration here.)

## Data
- **Stage 1 (Lean 245 pairs, private — runs strictly on `skampere1`):** `/lfs/skampere1/0/brando9/at3610_exp10/probes_exp10.jsonl` (SHA-256 `7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6`), exact Exp 19 `build_pairs` construction (`132` CORE + `76` `MS_GOLD` + `37` `BUG` = `245` pairs).
- **Stage 2 (RewardBench 611 pairs, public — runs on Mac using `vals-codex` and `personal-claude`):** Public `allenai/reward-bench` `filtered` split (`447` `math-prm` + `164` `hep-python`), verified 1:1 against `pair_id` set in `experiments/19_.../results/choices_qwen36_27b.csv`.
- **Prompt builder:** Exact Exp 19 `LEAN_PROMPT` and `RB_PROMPT` with the **fixed single-pass regex `_fill`** (unit-tested to preserve literal `{a}`/`{b}` inside prompts).
- Only per-pair choice CSVs (`pair_id,set,cluster,kind,level,order,choice,picked_good,valid`) enter `results/`; raw completions stay off-repo.

## Baselines
- All 7 open-weight judges from Exp 19 (`Qwen3.6-27B` through `Qwen2.5-7B`, `phi-4`, `Qwen3-32B-AWQ`) and Exp 10/20B pointwise 0–5 losses for `gpt-6-astra` and `claude-opus-5-5`.

## What would falsify it
- See explicit `NOT SUPPORTED` / `FALSIFIED` criteria above.

## Models and harnesses
- `gpt-6-astra` (`model_reasoning_effort="medium"`, Codex CLI `exec --sandbox read-only --ignore-user-config`): `stanford-codex` on `skampere1` (Stage 1 Lean), `vals-codex` on Mac (Stage 2 RewardBench).
- `claude-opus-5-5` (default effort, Claude Code CLI `--tools ""`): `stanford-claude` / `vals-claude` / `personal-claude` on `skampere1` (Stage 1 Lean), `personal-claude` / `vals-claude` on Mac (Stage 2 RewardBench).
- **Hard bans:** Never `agy`, never Llama 4, never paid API keys; `< 80%` usage guardrails enforced.

## Cost estimate
- `$0.00` extra spend (included subscriptions only).
