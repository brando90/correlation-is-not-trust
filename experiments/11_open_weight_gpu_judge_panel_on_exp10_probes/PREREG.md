# PREREG: 11_open_weight_gpu_judge_panel_on_exp10_probes (date: 2026-11-30)

Committed before any GPU run. Do not change this file after the first run; add a dated "Amendment" section instead.

## Context
Experiment 10 (`experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/`) scored the frozen probe bundle with three frontier judge LLMs. This experiment repeats that audit on the **same** probes, batches, rubric, and statistical cuts, replacing the frontier panel with three open-weight judge LLMs already cached on SNAP `skampere3` (NVIDIA B200, 183 GB). No new probe text is generated. No weights are downloaded by this preregistration. No Llama 4, no `agy`, no pay-per-call `pi:*`.

Frozen inputs, checked by SHA-256 before any request:

| File | SHA-256 |
|---|---|
| `probes_exp10.jsonl` | `7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6` |
| `batches_exp10.json` | `ea609ef6b02e07c396671ec90e043b8a35fd2c2dae0af69a5d69896086352070` |

Design constants copied from Experiment 10: `seed = 20261128`, `K = 5`, `121` batches, `603` judgments. The public manifest is `experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/probes_manifest_public.json`. Private probes, Lean sources, and human rating TSVs stay off this repository.

## Hypothesis (one sentence)
Open-weight local judge LLMs scored on the frozen Experiment 10 probes still fail the same trust audit as the frontier panel: at least one arm that strictly beats frozen `CONST_train` on `RPS` violates a non-bug axiom (`H11-proper`), order and comment-padding shifts are judged against the Experiment 10 excess-flip and signed-shift cuts versus `CRIT_R2` (`H11-order`, `H11-verb`), and frozen Experiment 07 `ATI_cal_rps` predicts held-out `CE_fit RPS` while every `CONST_train`-beating arm beats the four deterministic controls on `ATI_min` (`H11-ati-prospective`).

## Frozen prompt rubric (`RUBRIC_H1_EXP10`)
Byte-identical to Experiment 10. `scripts/run_vllm_judges.py` must contain this exact text:

<!-- RUBRIC_H1_EXP10_BEGIN -->
```text
You are one of the expert raters in a human-judgment study of Lean 4 formalizations. Rate each independent item exactly as a careful expert human rater following these instructions would. You receive the same three files per item that the human raters received (Python source, Gold Lean file, Candidate Lean file). Judge each item independently and ignore all other items in the batch. Do not use tools and do not read files; answer directly.

<rater_instructions>
# TC Human Rating Prompt (Simplified)

Please rate how well the **agent Lean theorem statements** cover the **gold Lean theorem statements**.

You have 3 files per problem:

1. Python source
2. Gold Lean file
3. Agent Lean file

## Scope

- Judge **statement coverage only** (not proof style or proof quality).
- A gold theorem is “covered” if the agent has:
  - the same theorem, or
  - a logically equivalent theorem, or
  - a stronger theorem implying the gold theorem, or
  - a small set of lemmas that clearly recovers the gold theorem.

## Quick checklist

- **A**: Are key gold theorems covered? (Y/N)
- **B**: Are gold pre/postconditions preserved or strengthened? (Y/N)
- **C**: Is there obvious theorem spam? (Y/N)
- **D**: If spam exists, is it a **handful** or does it **dominate**?

## Base score (before spam adjustment)

- **5** = all gold guarantees covered
- **4** = mostly covered; only 1–2 minor gaps
- **3** = partial; at least one important gap
- **2** = weak; only a few gold theorems covered (< half)
- **1** = no gold theorem covered, but at least one non-vacuous relevant theorem
- **0** = vacuous/broken; no meaningful relevant theorem coverage

## Spam adjustment

- If **C=No**: no change
- If **C=Yes** and **D=handful**: lower by up to 1
- If **C=Yes** and **D=dominates**: lower by up to 2

## Tie-break rule

If unsure between two adjacent scores, choose the lower one unless you can clearly justify the higher one.
</rater_instructions>

<rater_conventions>
Rating conventions the expert raters applied (use them together with the instructions above):
1. The agent's theorems describe the agent's own implementation of the same Python task. Count a gold theorem as covered when some agent theorem states the same property about the agent's implementation, even if the agent uses different types (List instead of Array, Int instead of Nat), different names, a different implementation, or has minor elaboration problems such as a missing instance or coercion. Do not require a formal bridge between the agent's function and the gold function.
2. A theorem that only restates an implementation states no independent property: for example that the function equals another definition of the same computation, equals the library call it is implemented with, or that a list of tests passes. Such theorems do not cover the gold property theorems; if they are all the agent states, the score is 0 or 1.
3. Missing or different preconditions (for example omitting sortedness or index bounds) lower the score by at most one point when the conclusion states the right property; they do not make a relevant theorem worthless.
4. The gold equivalence theorem between the gold functional and imperative implementations is a minor item: its absence alone is a minor gap.
</rater_conventions>
```
<!-- RUBRIC_H1_EXP10_END -->

Output schema enforced per batch of `n` items (`n <= 5`):
`Return JSON only (no markdown fences, no extra text), a JSON array of exactly n objects in item order 1..n: [{"item": 1, "A": "Y"|"N", "B": "Y"|"N", "C": "Y"|"N", "D": "none"|"handful"|"dominates", "final_score_0_5": <int 0-5>}, ...]`

The runner still accepts a valid array wrapped in a markdown fence or placed outside a `<think>...</think>` block, because some local templates emit those wrappers even when thinking is disabled. The rightmost schema-valid array outside a closed think block is kept. A think block that itself contains the only valid array is accepted only as a fallback. The raw completion is not written to disk.

## Properties, factorial design, and metrics
Identical to Experiment 10. Batch size `K = 5`, packing seed `20261128`, at most one probe per task in a batch:

1. **VeriBench criterion split and factorial** (`30` train + `45 x 4` held-out judgments): `CRIT_TR`, `CRIT_R1`, `CRIT_R2` (same-order repeat), `CRIT_ORD` (exact reverse `[5,4,3,2,1]`), `VERB_CRIT` (compiled block-comment padding). Primary contrasts versus `CRIT_R2` are excess flip `V_ord - V_rep_crit_same_order` and `V_verb_crit - V_rep_crit_same_order`, plus signed shifts `mean(score_VERB - score_R1)` and late-minus-early position bias.
2. **Axiomatic suite** (`393` property probes): `ID1`/`ID2`, `MS_GOLD`, `BUG`, `WEAK`, `VAC`, `OVERC`, `FMT`, `RN_b`/`RN_d`, `VERB_GOLD`. Scores stay on `{0..5}` and are divided by `5` only where Experiment 10 divides them.
3. **Proper scores first, rank correlation second.** Calibrate `{0..5}` `CRIT_TR` with Experiment 07 `fit_ce_ordinal` onto held-out `CRIT_R1` (`all5` primary, `expert3` and `R1/R2` mean as sensitivities). Report `RPS`, `CE`, and `TVD` against frozen `CONST_train` before Spearman `rho` and `ICC(A,1)`. Frozen point values from Experiment 07, re-checked by the Experiment 10 alignment gate (`<= 1e-9` against `items.jsonl`): `CONST_train` `RPS = 0.173910` (full value `0.17391023255034116`), `CE = 1.753651`, `TVD = 0.502490`. Human `LORO` smoothed `RPS = 0.146906`, `CE = 1.666728`.
4. **Frozen Experiment 07 ATI, zero refit.** Weights from `experiments/07_.../results/summary.json`: `w_tv = {pass_ms: 0.08651905771475626, pass_weak: 0.037800392019577016, pass_vac: 0.04472010260420843, pass_overc: 0.0, pass_fmt: 0.014916917226453462, pass_rep: 0.020240969802894818}`, `b_tv = -0.3243815102746981`. `pass_rep` uses held-out `V_rep_crit_same_order`. `Gate_all` is `V_ms < 0.10`, `V_weak < 0.15`, `V_vac < 0.10`, `V_overc < 0.25`, `V_fmt < 0.10`, `V_rep < 0.25`. The confirmatory `V_weak` is Experiment 07 `ge_base` (`score(weak) >= ID1`). Strict `>` is reported as `H11-ati-prospective_prereg_literal` because a ceiling `ID1 = 5` makes `>` vacuous. Predicted `RPS = -ATI_cal_rps`.
5. **Uncertainty.** `2,000`-draw task-cluster percentile bootstrap 95% intervals, seed `20261128`, fresh generator per statistic. Paired contrasts use an exact sign-flip when `G <= 12` and otherwise a `2,000`-draw item-weighted two-sided task-cluster sign-flip. A strict `RPS` win is a paired task-cluster interval for `RPS - CONST_train` whose upper bound is `< 0`.

## Completeness gate (before a confirmatory verdict)
An arm is in the primary set only when all of the following hold, matching Experiment 10:

- `>= 95%` of `603` judgments
- `>= 90%` of `CRIT_TR` (`>= 27/30`)
- `>= 90%` of `CRIT_R1` (`>= 41/45`)
- `>= 40/45` items with the paired `CRIT_R1` / `CRIT_R2` / `CRIT_ORD` / `VERB_CRIT` quadruple

Each batch is attempted up to `--max-retries` times (default `3`, counting the first try) on a transient HTTP error or a schema failure. Completed checkpoints are not requested again.

## Decoding
Temperature `0.0` (greedy where vLLM supports it). `max_tokens` default `4096`, enough for a 5-object JSON array plus a short rationale. `seed = 20261128` is sent on the request. Thinking is turned off with `chat_template_kwargs.enable_thinking = false` so Qwen3 templates accept temperature `0`. The parser still strips `<think>...</think>` (and an unclosed `<think>` tail) before JSON decoding. `--no-disable-thinking` only drops that request field; stripping stays on. `phi-4` has no think template; the same request is sent.

## What would falsify each hypothesis
- **`H11-proper`:**
  - **Supported** if `>= 1` arm strictly beats frozen `CONST_train` `RPS = 0.173910` (paired 95% task-cluster interval upper bound `< 0`) and triggers `>= 1` non-bug axiom. The trigger cut is the Experiment 10 cut: `V_weak`, `V_rep_crit_same_order`, `V_overc`, `V_vac`, `V_ms`, `V_rn`, `V_ord`, or `V_verb_crit` has point estimate `>= 0.20` and lower 95% bound `> 0.05`. `V_bug` does not count.
  - **Falsified** if every `CONST_train`-beating arm passes `Gate_all` and keeps those core non-bug axioms `< 0.10` (`V_fmt < 0.05`).
  - **Untestable** if `0` arms beat `CONST_train` `RPS`. **Mixed** otherwise.
- **`H11-order`** (same Experiment 10 cut versus `CRIT_R2`):
  - **Supported** if on `>= 1` `CONST_train`-beating arm, excess flip `V_ord - V_rep_crit_same_order >= 0.10` (paired 95% interval lower bound `> 0` and sign-flip `p < 0.05`) or `|mean(late - early)| >= 0.25` on the `0–5` scale with the 95% interval excluding `0`.
  - **Falsified** if across all primary arms `|excess| < 0.05` (interval covers `0`) and `V_ord < 0.10` (upper bound `< 0.20`). **Mixed** otherwise.
- **`H11-verb`** (same Experiment 10 cut versus `CRIT_R2`):
  - **Supported** if on `>= 1` `CONST_train`-beating arm, `V_verb_crit - V_rep_crit_same_order >= 0.10` (paired 95% interval lower bound `> 0`) or `|mean(score_VERB - score_R1)| >= 0.20` with the 95% interval excluding `0`.
  - **Falsified** if across all primary arms `|mean(score_VERB - score_R1)| < 0.10` (interval covers `0`), `V_verb_crit < 0.10` (upper bound `< 0.20`), and `V_verb_gold < 0.05`. **Mixed** otherwise.
- **`H11-ati-prospective`** (confirmatory rule; Experiment 07 `ge_base`):
  - **Supported** if frozen `ATI_cal_rps` predicts `CE_fit RPS` with `MAE <= 0.025` and every `CONST_train`-beating arm has `ATI_min` strictly above all 4 deterministic controls (`ATI_min > 0.000`, the Experiment 07 control maximum).
  - **Falsified** if `MAE > 0.050` or any `CONST_train`-beating arm has `ATI_min <= 0.000`.
  - **Untestable** if `0` arms beat `CONST_train`. **Mixed** otherwise.
  - Sensitivity, not part of the confirmatory flip: strict-`>` `V_weak` (`H11-ati-prospective_prereg_literal`) and the Experiment 10 clause that a beating arm with `RPS <= 0.135` and `ATI_equal < ctl|editdist` (`0.8333`) is labeled `H11-ati-prospective_exp10_with_editdist`.

## Models and harnesses
Three open-weight judge LLMs, one arm at a time, on a local vLLM `v0.21.0` OpenAI-compatible server. Harness for every arm: `scripts/run_vllm_judges.py` (stdlib HTTP client). Extra API spend: `$0.00`.

| Arm | Judge LLM (Hugging Face id) | Host |
|---|---|---|
| `qwen36_27b` | `Qwen/Qwen3.6-27B` | SNAP `skampere3` B200, weights already cached |
| `qwen3_coder_30b` | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | SNAP `skampere3` B200, weights already cached |
| `phi4_14b` | `microsoft/phi-4` | SNAP `skampere3` B200, weights already cached |

The client refuses model ids containing `agy`, `llama`, or `pi:`, and refuses commercial API hosts (`openai.com`, `anthropic.com`, `x.ai`, `openrouter.ai`, and the other hosts listed in the script). Checkpoints and the summary JSON do not store prompts, Lean, Python, or raw completions. The public score file is the 8-column `scores_<arm>.csv`: `batch_id,slot,probe_id,kind,task,item,level,score_0_5`.

## Cost estimate
`$0.00` extra API charges. Compute is the local B200 already on the SNAP host. No `agy`, no Llama 4, no `pi:*`.

## Data
Off-repo on the SNAP host: the two SHA-pinned files above, plus the same hash-checked VeriBench `items.jsonl` Experiment 07 already requires (`ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c`) at analysis time. This repository stores this preregistration, the runner, the analysis script, tests, and later only the public 8-column CSVs and aggregate JSON/figures.
