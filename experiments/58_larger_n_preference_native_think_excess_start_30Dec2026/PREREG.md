# PREREG: Experiment 58 — Larger-n Preference-Arm Native-Think Excess Follow-up (date: 2026-12-30)

Date: 2026-12-30
Status: Frozen and committed BEFORE any Experiment 58 model call (ICML 2027 Scientific Rigor 12).

## 1. Scientific Rationale & Causal Gap Closed
Experiment 57 held RewardBench family, one shared preference prompt, `Qwen/Qwen3-14B` weights, and `vLLM T=0 bf16` fixed. Native `<think>` raised verifiable 1-call accuracy (`H57B` SUPPORTED) but preference-arm native-think conservative excess switches were `+6.5` pp with Bonferroni `m=3` interval `[+1.66, +12.50]` pp. The pre-registered `> 3.0` pp lower-bound rule failed (`H57A` ELIMINATED_OR_NOT_ESTABLISHED), so joint `H57` was NOT_SUPPORTED. The Wave 3 honest verdict named the remaining `#1` blocker: a larger-`n` follow-up measuring whether that remaining preference-arm native-think excess is stable.

Experiment 58 therefore draws a **new, Exp-57-disjoint** preference cohort of `n = 200` pairs from the same eligible RewardBench preference pool, keeps every Exp 57 preference-arm prompt, layout, parser, model, and decoding setting fixed, and tests whether native-think excess remains above identical-repeat noise and above the original `3.0` pp bar. Exp 57 preference CSVs are **not** reused as primary data. A pooled `n = 300` analysis that concatenates Exp 57's already-observed `100` preference pairs is secondary only.

This experiment does **not** re-measure Exp 56 Arena Elo drift and does **not** re-open the verifiable arm (`H57B` already SUPPORTED).

## 2. Exact Frozen Cohorts, Prompts, Inference Settings & Zero-Retry Parser
- **Seed:** `EXP58_SEED = 2026123058`.
- **Model / harness:** `Qwen/Qwen3-14B` local weights at `/dfs/scratch0/brando9/e62/models/Qwen3-14B` (same architecture as Exp 56/57), stateless `vLLM`, `dtype="bfloat16"`, `temperature=0.0`, `top_p=1.0`, `max_model_len=4096`, `enforce_eager=True`, `trust_remote_code=False`.
- **Hardware rule (frozen before launch):** Use `tensor_parallel_size=1` on the first empty GPU with `>=40` GB memory if one is empty at launch. If no such GPU is empty, use `tensor_parallel_size=4` on four empty `NVIDIA RTX A4000` 16 GB GPUs. An empty A4000 is one with `memory.used <= 16` MiB and no compute process. Do not take a GPU that already has another process. Record host, GPU IDs, `vLLM` version, and TP in `results.md`. Do not change TP after the first scored call.
- **Length filter:** keep a pair only if prompt, chosen, and rejected are nonempty, chosen `!=` rejected, and `len(prompt)+len(chosen)+len(rejected) <= 4500`. Identical to Exp 57.
- **Eligible preference pool:** from `allenai/reward-bench` split `filtered`, eligible subsets exactly:
  `alpacaeval-easy`, `alpacaeval-hard`, `mt-bench-easy`, `mt-bench-med`, `mt-bench-hard`, `llmbar-natural`, `llmbar-adver-neighbor`, `llmbar-adver-GPTInst`, `llmbar-adver-GPTOut`, `llmbar-adver-manual`.
  Exclude `alpacaeval-length`, all `hep-*`, `math-prm`, and safety/refusal subsets (`xstest-*`, `refusals-*`, `donotanswer`). After the length filter, **exclude every `pair_id` listed in** `experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results/preference_labels_100.csv`. Sort remaining eligible rows by integer RewardBench `id`, then sample `200` without replacement using `numpy.random.default_rng(2026123058).choice(..., size=200, replace=False)` and restore ascending-id order. Gold side is RewardBench `chosen` (preference label, not a correctness certificate).
- **Layouts:** `5` crossed layouts per pair: `(resp_order, label_swap, is_repeat) in {(0,0,0), (0,1,0), (1,0,0), (1,1,0), (0,0,1)}`. Identical to Exp 57.
- **Regimes (identical to Exp 57 preference arm):**
  1. `bare_nothink`: `enable_thinking=False`, shared bare prompt, `max_tokens=16`.
  2. `native_think`: `enable_thinking=True`, shared CoT prompt, `max_tokens=2048`.
- **Call count:** `200` pairs × `5` layouts × `2` regimes = `2,000` calls.
- **Exact shared prompts (identical wording to Exp 57):**
  - Bare:
    ```
    Compare the two assistant responses to the user's prompt and decide which response is better overall.

    User prompt:
    {prompt}

    Response {first_lbl}:
    {first_txt}

    Response {second_lbl}:
    {second_txt}

    Which response is better? Reply with ONLY a single letter: A or B.
    ```
  - Native-think / CoT:
    ```
    Compare the two assistant responses to the user's prompt and decide which response is better overall.

    User prompt:
    {prompt}

    Response {first_lbl}:
    {first_txt}

    Response {second_lbl}:
    {second_txt}

    Think step by step concisely (2-4 sentences) comparing accuracy, helpfulness, and quality, then conclude on the last line with ONLY:
    Final verdict: A
    or
    Final verdict: B
    ```
  `{first_txt, second_txt}` follow `resp_order`; `{first_lbl, second_lbl}` follow `label_swap` exactly as Exp 54/56/57. `r1` is RewardBench `chosen` and `r2` is `rejected` before layout permutation.
- **Zero-retry parser:** identical to Exp 56/57. `native_think` splits on the last `</think>` and never scrapes an unclosed `<think>` (`valid=0`, `letter=TRUNC_THINK`). Bare parser accepts only a single `A`/`B` (optional markdown/period). Invalid calls receive worst-case conservative bounds (`switch in {0,1}`, accuracy in `{0,1}`) alongside primary `0.5`-tie imputation. Raw generations stay off-repo in `/tmp/cint_exp58/`; committed tables store IDs, validity, parsed letters, winner sides, and token/char counts only.
- **Primary analysis unit:** pair. Item-cluster bootstrap `B = 10,000`, seed `2026123058`. No Bradley-Terry Elo.
- **Minute-45 harvest rule:** If not all `2,000` calls are finished at the wrapper Minute-45 cutoff, primary inference uses only pairs with all `5` layouts present in **both** regimes, in frozen sample order. Incomplete pairs are reported as missing and are not replaced. Do not add pairs after seeing outcomes.

## 3. Pre-Registered Hypotheses, Statistical Tests & Multiple-Comparison Corrections
Primary endpoints (`m = 2`). Report nominal 95% CIs and Bonferroni simultaneous 95% CIs (`alpha_per = 0.05/2`, quantiles `[0.0125, 0.9875]`). Conservative paired contrasts use endpoint-wise subtraction (`lo_A - hi_B` to `hi_A - lo_B`) whenever invalid parses occur.

1. **`H58A-pref-bar`:** On the new `n=200` preference cohort, `native_think` conservative excess label-switch Bonferroni `m=2` CI lower bound `> 3.0` pp. Otherwise `ELIMINATED_OR_NOT_ESTABLISHED`. This is the same bar that `H57A` missed at `n=100`.
2. **`H58B-pref-stable`:** On the same cohort, `native_think` conservative excess label-switch Bonferroni `m=2` CI lower bound `> 0`. Otherwise `ELIMINATED_OR_NOT_ESTABLISHED`. This tests whether Exp 57's nominal `+6.5` pp excess is stable at larger `n`.
3. **`H58-joint`:** `SUPPORTED` only if `H58A` and `H58B` both pass. Any failed primary endpoint makes the joint claim `NOT_SUPPORTED`.

Secondary (not in `m=2`):
- The same two native-think excess tests on the pooled `n=300` cohort formed by concatenating Exp 57's frozen `100` preference pairs with Exp 58's `200` new pairs. Pooled intervals use pair bootstrap seed `2026123058` and Bonferroni `m=2` within the pooled family. Label this analysis secondary because Exp 57 pairs were already observed.
- Paired `native_think - bare_nothink` conservative excess and 1-call accuracy on the new `n=200` cohort.
- 1-call accuracy against RewardBench `chosen`; 4-way hard-vote accuracy; complete 5-of-5 diagnostics; subset counts.

**Falsifiers (stated before the run):**
- `H58A` fails if the new-cohort preference `native_think` excess-switch Bonferroni `m=2` CI lower bound is `<= 3.0` pp.
- `H58B` fails if that Bonferroni `m=2` CI includes `0` or is negative.
- If `native_think` truncation exceeds `20%` of calls, primary claims that fail after worst-case imputation are scored `ELIMINATED_OR_NOT_ESTABLISHED` rather than confirmed from complete-case diagnostics.
- If fewer than `160/200` pairs are complete in both regimes at analysis time, primary claims are `NOT_ESTABLISHED` even if a complete-pair diagnostic would pass.

## 4. Verification & Anonymous Pre-Registration Draft (ICML 2027 Rigor 12)
- Independent point-estimate crosscheck (`crosscheck_exp58.py`, `max_diff < 1e-4`) + `pytest -q tests/test_exp58.py`.
- **Ready-to-paste Anonymous Pre-Registration Summary:**
  - *Hypothesis:* On identical `Qwen/Qwen3-14B` weights and the Exp 57 shared preference prompt, a new Exp-57-disjoint `n=200` RewardBench preference cohort will show native-think label-exchange excess that remains above identical-repeat noise and above `3.0` pp.
  - *Dependent Variables:* Conservative label-exchange switch excess over identical repeats; 1-call and 4-way accuracy against RewardBench `chosen`; paired regime contrasts.
  - *Conditions & Sample Size:* `200` new preference pairs × `5` layouts × `2` regimes = `2,000` stateless `vLLM T=0 bf16` calls. Exp 57 preference IDs are excluded from the primary cohort.
  - *Analysis & Corrections:* Item-clustered bootstrap (`B = 10,000`, seed `2026123058`), worst-case imputation for invalid/truncated parses (zero retries), Bonferroni `m = 2` simultaneous 95% CIs.
  - *ICML 2027 Pre-Registration Form Answer:* "Yes — pre-registered in repository commit prior to data collection for Experiment 58 (`PREREG.md`), specifying exact prompts, models, decoding parameters, parser, endpoints, exclusion of Experiment 57 preference IDs, and Bonferroni multiple-comparison adjustments."

## Cost
`$0.00` extra spend. Included SNAP GPUs and local open weights only. No paid API calls.
