# PREREG: Experiment 53 — Five-Family Unseen-Prompt Matched Rating Forecast vs. Generated-Choice Instability (date: 2026-12-27)

Date: 2026-12-27
Status: Committed BEFORE any Experiment 53 model call.

## 1. Scientific Rationale
Experiment 52 showed on 200 reused HelpSteer2 prompts that `Qwen2.5-7B-Instruct` beat a constant rating forecast (`+0.0230`) while exhibiting `+27.38` percentage points of excess generated label-exchange switches, yet left the simultaneous contrast against a length-only forecast unresolved (`+0.0162 [-0.0023, 0.0332]`) and covered only one 7B model on previously exposed prompts (`ICML_READINESS.md`, 12-26-2026). Experiment 53 resolves both limitations prospectively on **550 strictly unseen, zero-overlap HelpSteer2 prompts** (`150` dev + `400` test, `2x` Exp 52's test size) across **5 distinct native-`bfloat16` model families** (including flagship 27B `google/gemma-3-27b-it`), comparing against both constant, length-only, and multi-feature surface baselines.

## 2. Cohort & Zero-Overlap Guarantee
- **Source:** Public `nvidia/HelpSteer2` `train` split (`20,324` rows = `10,162` prompt pairs with `helpfulness` in `{0..4}`).
- **Strict Zero-Overlap Exclusion:** Exclude EVERY prompt whose SHA-256 hash or normalized text appeared in ANY prior HelpSteer2 experiment (`Exps 27, 31, 32, 33, 37, 43, 44, 47, 49, 52`, plus the entire `validation` split). Programmatically assert `overlap == 0`.
- **Filtering & Deterministic Sampling (`seed = 2026122753`):** Keep prompt pairs with exactly 2 distinct non-empty responses (`chars <= 4000` each to avoid context truncation). Deterministically sample **`150` development prompts (`300` responses)** for ordinal calibration and **`400` held-out test prompts (`800` responses)**. Raw prompt/response text stays strictly off-repo (`/tmp/cint_exp53/`); only SHA-256 hashes, lengths, surface features, and human ratings enter `results/manifest.json` and `results/labels.csv`.

## 3. Models & Serving Protocol (`$0.00` Extra Spend)
Five distinct model families served in native `bfloat16` (zero quantization) on SNAP `skampere2` H200 (`vLLM 0.21.0`, `temperature=0.0`, `enforce_eager=True`, `VLLM_USE_DEEP_GEMM=0`):
1. `google/gemma-3-27b-it` (27B — Google Gemma 3)
2. `meta-llama/Llama-3.1-8B-Instruct` (8B — Meta Llama 3.1)
3. `Qwen/Qwen2.5-7B-Instruct` (7B — Alibaba Qwen 2.5, continuity anchor with Exps 50/52)
4. `mistralai/Mistral-7B-Instruct-v0.3` (7B — Mistral)
5. `allenai/OLMo-2-1124-7B-Instruct` (7B — AI2 OLMo 2)

## 4. Matched Measurement Channels (`4,700` Calls per Model, Zero Parse Retries)
On the **exact same `400` unseen test prompts (`800` responses)**:
1. **Isolated Rating Channel (`1,100` calls/model: `300` dev + `800` test, `batch_size=1`, `max_tokens=4`, `logprobs=20`):** Prompt asks for a single integer `0`–`4` rating of response helpfulness. Record both generated digit and first-token `0..4` logprobs. Fit cumulative-logit ordinal calibrators on the `150` dev prompts only for: `CONST_train`, `LENGTH_train` (character count), `SURFACE_train` (log-chars, newline count, markdown/bullet count), and each model's modal-digit and expected-rating forecasts. Evaluate on the `400` test prompts by strictly proper **Ranked Probability Score (`RPS`, primary)** and **Cross-Entropy (`CE`)**, plus **Total Variation Distance (`TVD`, *not* proper)** and Spearman $\rho$.
2. **Full Greedy Generated-Verdict Channel (`3,600` calls/model: `400` test prompts × `8` crossed `(response_order ∈ {0,1} × field_labels ∈ {AB,BA} × instr_order ∈ {AB,BA})` layouts + `1` identical repeat of `000`, `max_tokens=16`, `logprobs=20`):** Strict bare `A`/`B` parser (strip whitespace/special tokens; only exact `A` or `B` is valid; zero retries). Also record first-token bare `A`/`B` logprobs for continuous margin & 4-way symmetrization mitigation checks.

## 5. Primary Hypotheses, Decision Rules & Inference
- **Primary Inference:** `B = 20,000` paired prompt-cluster bootstrap resamples (`NumPy default_rng(2026122753)`) over the `400` test prompts (keeping both responses and all 9 generated calls per prompt together), with **simultaneous 95% Bonferroni intervals** (tails `0.025/3`) across the three joint contrasts:
  1. `CONST_train RPS - model RPS > 0`
  2. `LENGTH_train RPS - model RPS > 0`
  3. `Generated label-exchange switch rate - identical repeat rate > 10.0` percentage points (holding text positions and instruction fixed, swapping only field labels `A`/`B`; conservative lower bound treats unreadable exchanges as agreement and unreadable repeats as disagreement; reverse for upper bound).
- **Verdict Rule (`H53-joint-multifamily`):**
  - **SUPPORTED:** At least **`3/5` distinct model families** (including `google/gemma-3-27b-it`) strictly clear all three simultaneous 95% lower bounds (`> 0`, `> 0`, `> 10.0` pp).
  - **PARTIAL:** `1–2/5` clear all three, OR `>= 3/5` clear without `gemma-3-27b-it`.
  - **FALSIFIED:** `0/5` clear all three.
- **Secondary / Sensitivity Checks:**
  1. `SURFACE_train RPS - model RPS` (95% prompt-cluster CI).
  2. `B = 1,000` joint dev+test refit-in-the-loop sensitivity (`seed = 2026122754`).
  3. Independent second implementation (`crosscheck_exp53.py`) required to match all primary point estimates and CIs within `1e-6`.
  4. **Mitigation check (`H53-4way-symmetrization`):** Compare `1`-call generated verdict vs. `2`-order response-swap combined margin vs. `4`-way `(order × label)` symmetrized margin on label-exchange stability (`-> 0.0%` by symmetry) and agreement with HelpSteer2 high-gap (`|Δhelpfulness| >= 2`) pairs.
