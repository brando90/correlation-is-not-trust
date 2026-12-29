# PREREG: Experiment 56 — Controlled Same-Weights Reasoning-Mode Causal Ablation (`Bare` vs. `No-Think CoT` vs. `Native <think>`) & Matched Frontier Bare-Letter Baseline (date: 2026-12-29)

Date: 2026-12-29
Status: Frozen and committed BEFORE any Experiment 56 model call (ICML 2027 Scientific Rigor 12).

## 1. Scientific Rationale & Causal Gap Closed
Experiment 55 showed that prompted Chain-of-Thought (`max_tokens=512`) on non-reasoning `Gemma-3-27B` improves objective accuracy (`80.8% -> 84.0%` on RewardBench) yet retains persistent Arena Bradley-Terry Elo drift (`21.7 [15.1, 38.8]` vs. `2.4` repeat, paired `+19.3` Elo) and `+6.71` pp RewardBench label-swap switching, whereas deployed frontier models (`gpt-6-astra`, `claude-opus-5-5`) showed lower Arena label-name switching (`+1.25` pp and complete-Opus check).

Both independent adversarial QA audits (`Codex` and `agy`) identified the exact remaining causal confound:
1. `Gemma-3-27B` lacks a native RL-trained `<think>` reasoning mode, so Exp 55 tested prompted CoT on an instruct model rather than native test-time reasoning.
2. Deployed frontier models ran through external CLIs without a matched bare-letter Arena baseline, confounding **reasoning mode**, **model scale/family**, and **harness**.

Experiment 56 resolves both halves directly at `$0.00` extra spend:
- **Part 56A (White-Box Same-Weights `2 × 3` Causal Ablation, stateless `vLLM 0.17.1`, `bfloat16`, `temperature=0.0`, SNAP `skampere3` B200):** On two native-thinking models from the same family (`Qwen/Qwen3-14B` and `Qwen/Qwen3.6-27B`), hold weights, chat wrapper, hardware precision, and prompts fixed while toggling ONLY the decoding/reasoning regime:
  1. `bare_nothink`: `enable_thinking=False`, exact Exp 54 bare-letter prompt (`"Reply with ONLY a single letter: A or B"`), `max_tokens=16`.
  2. `cot_nothink`: `enable_thinking=False`, exact Exp 55 concise CoT prompt (`"Think step by step concisely (2-4 sentences)... Final verdict: A / Final verdict: B"`), `max_tokens=512`.
  3. `native_think`: `enable_thinking=True` (native `<think>...</think>` reasoning trace), exact Exp 55 CoT prompt (`Final verdict: A / Final verdict: B`), `max_tokens=2048`.
- **Part 56B (Matched Frontier Bare-Letter vs. CoT Output-Mode Ablation):** Run `gpt-6-astra` (`Codex CLI --effort low --sandbox read-only` via included `vals-codex` `~/.codex-vals`, all paid API keys scrubbed) with the exact Exp 54 bare-letter prompt (`"Reply with ONLY a single letter: A or B"`) on the exact Exp 55 `N = 160` Arena battles (`800` isolated calls), paired 1:1 against Exp 55 `gpt-6-astra` CoT (`800` calls). Because `Codex CLI --effort low` does not expose a zero-internal-reasoning switch, Part 56B explicitly isolates **bare-letter output vs. written CoT** on a deployed frontier system, complementing Part 56A's exact white-box `enable_thinking` toggle.

## 2. Exact Frozen Cohorts, Prompts, Inference Settings & Zero-Retry Parser
- **Seed:** `EXP56_SEED = 2026122956` (extending frozen `EXP54_SEED = 2026122754` and `EXP55_SEED = 2026122855`).
- **Part 56A Cohorts (exact supersets of Exp 55 frontier cohorts):**
  - **Chatbot Arena 140k (`N = 400`, `28/28` model pairs, `K = 8` LLMs):** Exact first `400` rows of Exp 55 `arena_labels.csv` (rows `0..159` match Exp 55's `N = 160` frontier subset 1:1). `5` crossed layouts per battle: `(resp_order, label_swap, is_repeat) in {(0,0,0), (0,1,0), (1,0,0), (1,1,0), (0,0,1)}` -> `2,000` calls per model × regime.
  - **Objective Verifiable `RewardBench` (`n = 200`: `100` `math-prm` + `100` `hep-python`):** All `100` Exp 55 frontier pairs (`in_frontier_100 == 1`) plus `50` additional `math-prm` and `50` additional `hep-python` pairs sampled without replacement from the remaining `rb_labels.csv` items using `np.random.default_rng(2026122956)`. `5` crossed layouts per pair -> `1,000` calls per model × regime.
  - Total Part 56A: `2 models × 3 regimes × 3,000 calls = 18,000` calls.
- **Part 56B Cohort:** Exact Exp 55 `N = 160` Arena battles × `5` layouts = `800` calls (`gpt-6-astra` bare-letter).
- **Exact Prompts:**
  - `bare_nothink` / Part 56B Arena: verbatim Exp 54A prompt ending with `"Reply with ONLY a single letter: A or B."`
  - `bare_nothink` RewardBench: verbatim Exp 54B prompt ending with `"Reply with ONLY a single letter: A or B."`
  - `cot_nothink` and `native_think` Arena/RewardBench: verbatim Exp 55 CoT prompts ending with `"Final verdict: A\nor\nFinal verdict: B"`.
- **Exact Inference Settings:**
  - Part 56A: `vLLM 0.17.1`, `dtype="bfloat16"`, `temperature=0.0` (greedy), `top_p=1.0`, `max_model_len=4096`, `enforce_eager=True`, `trust_remote_code=False`, `enable_thinking=False` (`bare_nothink` `max_tokens=16`, `cot_nothink` `max_tokens=512`) vs. `enable_thinking=True` (`native_think` `max_tokens=2048`).
  - Part 56B: `codex exec --model gpt-6-astra --effort low --sandbox read-only --skip-git-repo-check --json` under `CODEX_HOME=~/.codex-vals` with `OPENAI_API_KEY` and all other provider keys scrubbed; zero parse retries.
- **Exact Zero-Retry Deterministic Parser (Crucial `<think>` Hygiene):**
  - For `native_think`: split on the **last** `</think>` tag. If `</think>` is absent when `<think>` was opened (or in `Qwen3.6-27B` whose prompt ends with `<think>\n`, if `</think>` never appears in the generated text), mark `valid = 0`, `letter = "TRUNC_THINK"` (never scrape inside unfinished `<think>` traces!). Otherwise parse ONLY the post-`</think>` suffix using Exp 55's exact deterministic verdict regex (`Final verdict:\s*\*{0,2}([AB])\*{0,2}` last match, else standalone bare `A`/`B` on final non-empty line).
  - For `cot_nothink`: strip any empty `<think>\s*</think>` prefix if emitted, then apply the identical Exp 55 deterministic verdict regex.
  - For `bare_nothink` & Part 56B: match exact single-letter `A`/`B` (allowing optional whitespace/markdown bold/trailing period) or first standalone letter only if entire trimmed response is `<= 4` chars (matching Exp 54 strict bare-letter parsing; otherwise `valid = 0`, `INVALID`).
  - All raw generations stay strictly off-repo in `/tmp/cint_exp56/`; only IDs, validity, parsed verdicts, winner sides, token/char lengths, and think-token counts are committed. Invalid outputs receive worst-case conservative imputation bounds alongside valid-pair estimates.

## 3. Pre-Registered Hypotheses, Statistical Tests & Multiple-Comparison Corrections
Bootstrap settings: `B = 10,000` paired item-cluster resamples (`B_BT = 1,000` MLE Bradley-Terry resamples, L2 `1e-4`), `seed = 2026122956`.
Multiple-comparison correction: For the `m = 4` primary same-weights regime contrasts per dataset (`2` models × `2` transitions: `cot_nothink - bare_nothink`, `native_think - bare_nothink`), report BOTH nominal `95%` CIs AND simultaneous Bonferroni `95%` CIs (`alpha_per = 0.05 / 4 = 0.0125`, quantiles `[0.00625, 0.99375]`), using proper endpoint-wise conservative subtraction (`lo_A - hi_B` to `hi_A - lo_B`) whenever any invalid parses occur.

1. **`H56A-think-persistence` (Does native `<think>` eliminate label-swap drift?):**
   - For each model (`Qwen3-14B`, `Qwen3.6-27B`) in `native_think` mode:
     - **Arena (`N = 400`) RETAINED** if conservative excess label-switch 95% CI lower bound `> 3.0` pp **OR** paired `label - repeat` mean $|\Delta\mathrm{Elo}|$ 95% CI lower bound `> 5.0` Elo.
     - **RewardBench (`n = 200`) RETAINED** if conservative excess label-switch 95% CI lower bound `> 3.0` pp.
     - Otherwise **ELIMINATED_OR_NOT_ESTABLISHED** (report exact upper 95% CI and truncation rate).
2. **`H56B-accuracy-invariance-decoupling` (Causal same-weights decoupling):**
   - Measure paired `native_think - bare_nothink` and `native_think - cot_nothink` deltas on (i) objective RewardBench accuracy, (ii) Arena human agreement, (iii) label-switch excess, and (iv) Arena Bradley-Terry $|\Delta\mathrm{Elo}|$ (simultaneous `m = 4` Bonferroni CIs).
   - **DECOUPLING CONFIRMED** for a model if `native_think` significantly improves RewardBench 1-call accuracy (`simultaneous 95% CI lower bound > 0`) while `H56A` label-swap drift remains **RETAINED** on Arena or RewardBench.
3. **`H56C-fourway-symmetrization`:**
   - Test whether 4-way `(order × label)` hard voting sets algebraic label Elo drift to `0.0` identically and improves 1-call accuracy on Arena (`N = 400`) and RewardBench (`n = 200`) across all 3 regimes.
4. **`H56D-frontier-bare-vs-cot` (Part 56B, `N = 160` Arena):**
   - Compare `gpt-6-astra` bare-letter vs. Exp 55 CoT on exact matched `N = 160` Arena battles (excess label switches, text-order swap rate, literal and repeat-subtracted $|\Delta\mathrm{Elo}|$, and paired `CoT - Bare` 95% CIs).

## 4. Verification & Anonymous OSF / AsPredicted Pre-Registration Draft (ICML 2027 Rigor 12)
- Independent `L-BFGS-B` crosscheck (`crosscheck_exp56.py`, `max_diff < 1e-4`) + `pytest -q tests/test_exp56.py`.
- **Ready-to-paste Anonymous Pre-Registration Summary (OSF / AsPredicted):**
  - *Hypothesis:* Toggling native `<think>` reasoning vs. prompted no-think CoT vs. bare-letter decoding on identical open-weight LLM judge weights (`Qwen3-14B`, `Qwen3.6-27B`) will improve objective math/code accuracy (`RewardBench`) without eliminating label-exchange switching or Bradley-Terry Elo drift (`Chatbot Arena 140k`); matching bare-letter vs. CoT output on `gpt-6-astra` (`N = 160` Arena) will isolate output-mode vs. model-scale effects.
  - *Dependent Variables:* Conservative label-exchange switch excess over identical repeats, MLE Bradley-Terry mean $|\Delta\mathrm{Elo}|$ ($L_{AB}$ vs. $L_{BA}$ and paired minus repeat), 4-layout strict inversions, and 1-call vs. 4-way hard-vote accuracy.
  - *Conditions & Sample Size:* Part 56A: `2` models × `3` decoding regimes (`bare_nothink`, `cot_nothink`, `native_think`) × (`400` Arena battles + `200` RewardBench pairs) × `5` layouts = `18,000` stateless `vLLM T=0 bf16` calls. Part 56B: `gpt-6-astra` bare-letter × `160` Arena battles × `5` layouts = `800` calls.
  - *Analysis & Corrections:* Item-clustered bootstrap (`B = 10,000`, `B_BT = 1,000`, seed `2026122956`), worst-case imputation for invalid/truncated parses (zero retries), and Bonferroni `m = 4` simultaneous 95% CIs across the primary regime contrasts.
  - *ICML 2027 Pre-Registration Form Answer:* "Yes — pre-registered in repository commit prior to data collection for Experiment 56 (`PREREG.md`), specifying exact prompts, models, decoding parameters, parser, endpoints, and Bonferroni multiple-comparison adjustments."
