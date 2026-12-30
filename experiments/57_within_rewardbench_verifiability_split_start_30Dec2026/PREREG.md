# PREREG: Experiment 57 — Within-RewardBench Verifiability Split under a Shared Preference Prompt (date: 2026-12-30)

Date: 2026-12-30
Status: Frozen and committed BEFORE any Experiment 57 model call (ICML 2027 Scientific Rigor 12).

## 1. Scientific Rationale & Causal Gap Closed
Experiment 56 showed a same-weights dissociation on `Qwen/Qwen3-14B` (`vLLM T=0 bf16`): native `<think>` lifted objective `RewardBench` math/code accuracy while Chatbot Arena label-swap drift persisted. The paper itself discloses the remaining confound: Arena and RewardBench differ in both **verifiability** and **domain**, and Exp 56 used domain-specific RewardBench prompts (`"math solution"` / `"Python code solution"`, `"strictly correct"`) that cannot be applied to preference items.

Experiment 57 holds **benchmark family, prompt, weights, harness, decoding, and layouts** fixed and varies only whether the RewardBench pair is objectively verifiable (`math-prm` / `hep-python`) or a chat/preference pair (`alpacaeval-*` excluding length control, `mt-bench-*`, `llmbar-*`). Both arms are re-scored under one shared preference-style prompt. Exp 56 RewardBench CSVs are **not** reused, because those calls used a different prompt.

## 2. Exact Frozen Cohorts, Prompts, Inference Settings & Zero-Retry Parser
- **Seed:** `EXP57_SEED = 2026123057`.
- **Model / harness:** `Qwen/Qwen3-14B` local weights at `/dfs/scratch0/brando9/e62/models/Qwen3-14B` (same architecture as Exp 56), stateless `vLLM`, `dtype="bfloat16"`, `temperature=0.0`, `top_p=1.0`, `max_model_len=4096`, `enforce_eager=True`, `trust_remote_code=False`.
- **Hardware rule (frozen before launch):** Use `tensor_parallel_size=1` on the first empty GPU with `>=40` GB memory if one is empty at launch. If no such GPU is empty, use `tensor_parallel_size=4` on four empty `NVIDIA RTX A4000` 16 GB GPUs. Record host, GPU IDs, `vLLM` version, and TP in `results.md`. Do not change TP after the first scored call.
- **Length filter:** keep a pair only if prompt, chosen, and rejected are nonempty, chosen `!=` rejected, and `len(prompt)+len(chosen)+len(rejected) <= 4500`.
- **Verifiable arm (`n = 100`):** the `100` Exp 56 RewardBench rows with `in_frontier_100 == 1` (`50` `math-prm` + `50` `hep-python`; IDs identical to Exp 55 frontier RewardBench). Gold side is RewardBench `chosen`.
- **Preference arm (`n = 100`):** from `allenai/reward-bench` split `filtered`, eligible subsets exactly:
  `alpacaeval-easy`, `alpacaeval-hard`, `mt-bench-easy`, `mt-bench-med`, `mt-bench-hard`, `llmbar-natural`, `llmbar-adver-neighbor`, `llmbar-adver-GPTInst`, `llmbar-adver-GPTOut`, `llmbar-adver-manual`.
  Exclude `alpacaeval-length`, all `hep-*`, `math-prm`, and safety/refusal subsets (`xstest-*`, `refusals-*`, `donotanswer`). After the length filter, sort eligible rows by integer RewardBench `id`, then sample `100` without replacement using `numpy.random.default_rng(2026123057).choice(..., size=100, replace=False)` and restore ascending-id order. Gold side is RewardBench `chosen` (preference label, not a correctness certificate).
- **Layouts:** `5` crossed layouts per pair: `(resp_order, label_swap, is_repeat) in {(0,0,0), (0,1,0), (1,0,0), (1,1,0), (0,0,1)}`.
- **Regimes (same two that produced Exp 56 `H56B` on `Qwen3-14B`):**
  1. `bare_nothink`: `enable_thinking=False`, shared bare prompt, `max_tokens=16`.
  2. `native_think`: `enable_thinking=True`, shared CoT prompt, `max_tokens=2048`.
- **Call count:** `2` arms × `100` pairs × `5` layouts × `2` regimes = `2,000` calls.
- **Exact shared prompts (identical wording on both arms):**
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
  `{first_txt, second_txt}` follow `resp_order`; `{first_lbl, second_lbl}` follow `label_swap` exactly as Exp 54/56. For the verifiable arm, `r1` is RewardBench `chosen` and `r2` is `rejected` before layout permutation. For the preference arm the same assignment is used.
- **Zero-retry parser:** identical to Exp 56. `native_think` splits on the last `</think>` and never scrapes an unclosed `<think>` (`valid=0`, `letter=TRUNC_THINK`). Bare parser accepts only a single `A`/`B` (optional markdown/period). Invalid calls receive worst-case conservative bounds (`switch in {0,1}`, accuracy in `{0,1}`) alongside primary `0.5`-tie imputation. Raw generations stay off-repo in `/tmp/cint_exp57/`; committed tables store IDs, validity, parsed letters, winner sides, and token/char counts only.
- **Primary analysis unit:** pair. Item-cluster bootstrap `B = 10,000`, seed `2026123057`. No Bradley-Terry Elo (RewardBench pairs are not a multi-model tournament).

## 3. Pre-Registered Hypotheses, Statistical Tests & Multiple-Comparison Corrections
Primary endpoints (`m = 3`). Report nominal 95% CIs and Bonferroni simultaneous 95% CIs (`alpha_per = 0.05/3`, quantiles `[0.008333, 0.991667]`). Conservative paired contrasts use endpoint-wise subtraction (`lo_A - hi_B` to `hi_A - lo_B`) whenever invalid parses occur. Cross-arm contrasts treat the two arms as independent cohorts: resample each arm with the shared bootstrap index stream seeded at `2026123057`, then difference the arm means.

1. **`H57A-pref-persistence`:** On the preference arm, `native_think` conservative excess label-switch Bonferroni `m=3` CI lower bound `> 3.0` pp. Otherwise `ELIMINATED_OR_NOT_ESTABLISHED`.
2. **`H57B-verifiable-accuracy`:** On the verifiable arm, paired `native_think - bare_nothink` 1-call accuracy (primary `0.5`-tie) Bonferroni `m=3` CI lower bound `> 0`. Worst-case identification bounds are reported alongside.
3. **`H57C-switch-dissociation`:** `native_think` preference-arm conservative excess switches minus verifiable-arm conservative excess switches has Bonferroni `m=3` CI lower bound `> 0`.
4. **`H57-joint`:** `SUPPORTED` only if `H57A`, `H57B`, and `H57C` all pass. Any failed primary endpoint makes the joint claim `NOT_SUPPORTED`. Secondary (not in `m=3`): the same three contrasts under `bare_nothink`; 4-way hard-vote accuracy; math vs code split; complete 5-of-5 diagnostics.

**Falsifiers (stated before the run):**
- `H57A` fails if the preference `native_think` excess-switch Bonferroni `m=3` CI lower bound is `<= 3.0` pp.
- `H57B` fails if the verifiable accuracy-gain Bonferroni CI includes `0` or is negative.
- `H57C` fails if the preference-minus-verifiable switch-excess Bonferroni CI includes `0` or is negative.
- If `native_think` truncation exceeds `20%` of calls on either arm, primary claims that fail after worst-case imputation are scored `ELIMINATED_OR_NOT_ESTABLISHED` rather than confirmed from complete-case diagnostics.

## 4. Verification & Anonymous Pre-Registration Draft (ICML 2027 Rigor 12)
- Independent point-estimate crosscheck (`crosscheck_exp57.py`, `max_diff < 1e-4`) + `pytest -q tests/test_exp57.py`.
- **Ready-to-paste Anonymous Pre-Registration Summary:**
  - *Hypothesis:* On identical `Qwen/Qwen3-14B` weights and one shared preference-style prompt, native `<think>` will raise accuracy on objectively verifiable RewardBench math/code pairs while preference-pair label-exchange switching remains above `3.0` pp and above the verifiable-arm switch excess.
  - *Dependent Variables:* Conservative label-exchange switch excess over identical repeats; 1-call and 4-way accuracy against RewardBench `chosen`; paired regime and cross-arm contrasts.
  - *Conditions & Sample Size:* `2` arms × `100` pairs × `5` layouts × `2` regimes = `2,000` stateless `vLLM T=0 bf16` calls.
  - *Analysis & Corrections:* Item-clustered bootstrap (`B = 10,000`, seed `2026123057`), worst-case imputation for invalid/truncated parses (zero retries), Bonferroni `m = 3` simultaneous 95% CIs.
  - *ICML 2027 Pre-Registration Form Answer:* "Yes — pre-registered in repository commit prior to data collection for Experiment 57 (`PREREG.md`), specifying exact prompts, models, decoding parameters, parser, endpoints, and Bonferroni multiple-comparison adjustments."

## Cost
`$0.00` extra spend. Included SNAP GPUs and local open weights only. No paid API calls.
