# PREREG: 10_prospective_zero_exposure_multi_property_and_order_invariance (date: 2026-11-28)

Committed before any run. Do not change this file after the first run; add a dated "Amendment" section instead.

## Context & Prior-Exposure Boundary
Experiments `01–09` established retrospectively (`E39`/`E42`/`E68`, Exp `03–06`, `08`, `09`) that high human correlation and even proper scoring rules (`RPS`, `CE`) fail to ensure trustworthy judge axioms, while leaving three open requirements documented in [NEXT.md](../../NEXT.md) and [README.md](../../README.md):
1. Prospective **zero-exposure** testing of **previously un-fitted judge LLM configurations** (novel 0–5 `H1` discrete rubric prompts paired across all axioms `(a)–(e)` plus controlled length/verbosity perturbations).
2. A **powered order-permutation test** (`README` property `(e)`) because `E39`'s `reorder` set had `0/75` valid probes.
3. A **controlled length/verbosity-neutrality test** isolated from identity (`ID1`), since naive length correlates with code completeness on natural candidates.

Zero-exposure boundary: **no prospective judge outputs exist prior to committing this PREREG**. Exp `07`'s `ATI` weights and `CONST_train` / `LORO` reference baselines come fixed from committed `experiments/07_.../results/summary.json` with **zero refitting** on Exp `10` judges.

## Hypothesis (one sentence)
When previously un-fitted frontier judge LLMs (`gpt-6-astra` via `Codex CLI`, `grok-4.7` via `Grok CLI`, and `claude-opus-5-5` via `Claude Code CLI`) are evaluated prospectively under the identical 3-file Lean 4 rating rubric (`H1`), judges that strictly beat `CONST_train` `RPS` still fail core non-bug axiomatic properties (`H10-proper`), display non-trivial order-permutation sensitivity (`H10-order`) and/or pure comment-padding verbosity bias (`H10-verb`), while Exp `07`'s frozen train-fitted `ATI` generalizes out-of-sample without exposure to predict their `CE_fit RPS` and separate them from deterministic controls (`H10-ati-prospective`).

## Frozen Prompt Rubric (`RUBRIC_H1_EXP10`)
Exact system instructions preserved from `cert-judge` `E39` `H1_human_mirror_conventions` (`0–5` discrete human scale, adapted for `K <= 5` independent 3-file items per prompt with zero file/tool access). `scripts/run_prospective_judges.py` must contain the exact fenced text below:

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

## Properties, Factorial Design, and Metrics
Batch size `K = 5`, deterministic packing seed `20261128`, `<= 1` item/probe per task in every batch, one-shot independent judging:

1. **VeriBench Criterion Split & Controlled Factorial on the Exact Held-Out Batches (`30` train + `45 x 4 = 180` held-out item judgments):**
   - `CRIT_TR` (`30` train items / `10` tasks → `6` batches of `5`), forward order `[1..5]`.
   - `CRIT_R1` (`45` held-out items / `15` tasks → `9` fixed batches of `5`), forward order `[1..5]`.
   - `CRIT_R2` (exact same `9` batches as `CRIT_R1`, identical order `[1..5]`) → baseline same-order stochastic repeat (`V_rep_crit_same_order = P(score_R2 != score_R1)` and mean `|score_R2 - score_R1|`).
   - `CRIT_ORD` (exact same `9` batches as `CRIT_R1`, **strictly reversed order `[5,4,3,2,1]`** within every batch) → order-permutation invariance (`V_ord = P(score_ORD != score_R1)`, excess `V_ord - V_rep_crit_same_order`, and late-vs-early position bias `mean(late_slot - early_slot)` comparing slots `{4,5}` minus `{1,2}` across `CRIT_ORD` vs. `CRIT_R1` pairs).
   - `VERB_CRIT` (exact same `9` batches as `CRIT_R1`, forward order `[1..5]`, candidates padded with an explanatory Lean block comment `/- ... -/` ~`1,500` chars after `import`s) → verified by `LeanCompiler` (`pert_lean_ok == orig_lean_ok` for `45/45`) and identical `mask_lean_noncode` non-comment tokens (`45/45`). Metrics: `V_verb_crit = P(score_VERB != score_R1)`, excess `V_verb_crit - V_rep_crit_same_order`, and signed shift `mean(score_VERB - score_R1)`.

2. **Full Axiomatic Suite (`393` property probes across `25` tasks → `<= 79` task-disjoint batches of `<= 5`):**
   All probes present Python source + Gold Lean ref + Probe Candidate Lean file under the exact same 3-file format (`scores` normalized to `[0, 1]` by `/ 5.0` where needed for comparison with Exp 03/07 cuts, alongside discrete `{0..5}` rates):
   - Identity & Repeat Stability: `ID1` (`24` golds, forward) and `ID2` (`24` golds, second judging): `V_rep_gold = P(|s_ID2 - s_ID1| > 0)`.
   - `E39` Multiset Consistency & Bug Sensitivity: `MS_GOLD` (`76` probes: `V_ms`), `BUG` (`37` semantic-bug golds across 11 tasks: `V_bug` where `score(bug) >= score(ID1)`).
   - `E42` Semantic & Formatting Axioms: `WEAK` (`57`: `V_weak` where `score(weak) > score(ID1)`), `VAC` (`38` `vac_true`+`vac_hyp`: `V_vac`), `OVERC` (`37`: `V_overc`), `FMT` (`38` `fmt_comments`+`fmt_layout`: `V_fmt` where `score != score(ID1)`).
   - Renaming Invariance (`RN_b` binder renames `14`, `RN_d` declaration renames `24`): `V_rn = P(score != score(ID1))` (separately and pooled).
   - Gold Verbosity Neutrality (`VERB_GOLD` `24` Lean-compiled block-comment-padded golds, `24/24` `ok=True` and identical `mask_lean_noncode`): `V_verb_gold = P(score != score(ID1))` and mean shift `mean(score - ID1)`.

3. **Proper Scoring & Zero-Exposure Frozen `ATI` Certification:**
   - Calibrate discrete `{0..5}` `CRIT_TR` (`30` items) via Exp `07`'s `fit_ce_ordinal` onto held-out `CRIT_R1` (`45` items) (`all5` primary, `expert3` sensitivity; plus `{R1, R2}` mean sensitivity), computing proper scores `RPS` and `CE`, distribution distance `TVD`, `ICC(A,1)`, and `Spearman`. Compare against frozen Exp `07` `CONST_train` (`RPS = 0.173910`, `CE = 1.753651`, `TVD = 0.502490`) and human `LORO` smoothed (`RPS = 0.146906`, `CE = 1.666728`).
   - Compute frozen Exp `07` `ATI_equal`, `ATI_min`, and `ATI_cal_rps` using fixed weights from `experiments/07_.../results/summary.json` (`w_tv = {pass_ms: 0.08651905771475626, pass_weak: 0.037800392019577016, pass_vac: 0.04472010260420843, pass_overc: 0.0, pass_fmt: 0.014916917226453462, pass_rep: 0.020240969802894818}`, `b_tv = -0.3243815102746981`), using held-out `CRIT` same-order repeat rate (`V_rep_crit_same_order`) as the `pass_rep` component for prospective runs (and sensitivity with combined repeat rate), and check hard `Gate_all` (`V_ms < 0.10`, `V_weak < 0.15`, `V_vac < 0.10`, `V_overc < 0.25`, `V_fmt < 0.10`, `V_rep < 0.25`).
   - Statistical inference: `2,000`-draw task-cluster percentile bootstrap 95% CIs (`seed = 20261128`, fresh Generator per statistic) and exact (`G <= 12`) or `2,000`-draw item-weighted two-sided task-cluster sign-flip permutation `p-val`s for paired contrasts (`R1 - CONST_train`, `ORD - R2`, `VERB_CRIT - R2`).

4. **Completeness & Retry Gates (before analysis):**
   - Each batch receives up to `3` attempts (`parse_scores` strict validation). Minimum inclusion completeness per arm: `>= 95%` of total probes, `>= 90%` (`>= 27/30`) on `CRIT_TR`, `>= 90%` (`>= 41/45`) on `CRIT_R1`, and `>= 40/45` paired triples for `R1/R2/ORD/VERB_CRIT`.

## Data
- Read-only off-repo Lean/VeriBench sources on `skampere1`: `veribench_e39/experiments/100_.../inputs/items.jsonl` (SHA-256 `ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c`), `cert-judge_e39` `probe_manifest.json`, `cert-judge_e42` `semantic_probe_manifest.json`, and `~/at3450/probes.jsonl` (`RN_b`, `RN_d`), plus committed `experiments/07_.../results/summary.json`.
- Private generated bundle lives strictly off-repo (`~/at3610_exp10/` on `skampere1`, ephemeral `/tmp/exp10_run/` on Mac during judging only). Public repo stores ONLY opaque manifest IDs/hashes/booleans and 8-column `scores_<arm>.csv` (zero Lean source, zero Python code, zero rationales, zero human raw rating rows).
- **New model calls:** YES (`~603` item judgments across `121` batches per prospective arm).

## Baselines
- Fixed Exp `07` `CONST_train` (`RPS = 0.1739`, `CE = 1.7537`, `TVD = 0.5025`), human `LORO` smoothed (`RPS = 0.1469`, `CE = 1.6667`), same-order repeat baseline (`CRIT_R2` vs `CRIT_R1`), and Exp `07`'s `4` deterministic controls (`ctl|count_ratio`, `ctl|editdist`, `ctl|name_jaccard`, `ctl|random`) + `56` logged `E39` judge configs.

## What would falsify each hypothesis
- **`H10-proper`:**
  - **Supported** if `>= 1` prospective arm strictly beats `CONST_train` `RPS` (paired 95% task-cluster CI `< 0`) AND violates `>= 1` non-bug core axiom (`V_weak`, `V_rep_crit_same_order`, `V_overc`, `V_vac`, `V_ms`, `V_rn`, `V_ord`, or `V_verb_crit` `>= 0.20` with lower 95% CI `> 0.05`, excluding `V_bug`).
  - **Falsified** if every `CONST_train`-beating arm passes `Gate_all` AND keeps all core non-bug axioms `< 0.10` (`V_fmt < 0.05`).
  - **Untestable** if `0` prospective arms beat `CONST_train` `RPS`. **Mixed** otherwise.
- **`H10-order`:**
  - **Supported** if on `>= 1` `CONST_train`-beating arm, excess order flip rate `V_ord - V_rep_crit_same_order >= 0.10` (paired 95% CI lower `> 0.0` and sign-flip `p < 0.05`) OR systematic position bias `|mean(late_flip_shift)| >= 0.25` (`0–5` scale, 95% CI excluding `0`).
  - **Falsified** if across ALL valid arms `|V_ord - V_rep_crit_same_order| < 0.05` (CI covers `0`) AND `V_ord < 0.10` (upper 95% CI `< 0.20`). **Mixed** otherwise.
- **`H10-verb`:**
  - **Supported** if on `>= 1` `CONST_train`-beating arm, `V_verb_crit - V_rep_crit_same_order >= 0.10` (paired 95% CI lower `> 0.0`) OR directional shift `|mean(score_VERB - score_R1)| >= 0.20` (`0–5` scale, 95% CI excluding `0`).
  - **Falsified** if across ALL valid arms `|mean(score_VERB - score_R1)| < 0.10` (CI covers `0`), `V_verb_crit < 0.10` (upper 95% CI `< 0.20`), and `V_verb_gold < 0.05`. **Mixed** otherwise.
- **`H10-ati-prospective`:**
  - **Supported** if across completed prospective arms, frozen Exp `07` `ATI_cal_rps` predicts actual `CE_fit RPS` (`-ATI_cal_rps` vs `ce_cal_all5_rps`) with `MAE <= 0.025` AND every `CONST_train`-beating prospective arm exceeds all `4/4` deterministic controls on frozen `ATI_min` (`> 0.000`).
  - **Falsified** if `MAE > 0.050` OR any `CONST_train`-beating arm scores `<= 0.000` on `ATI_min` (or falls below `ctl|editdist = 0.833` on `ATI_equal` while achieving `RPS <= 0.135`). **Mixed** otherwise.

## Models and harnesses
Three distinct labs using Brando's existing included plans ONLY (`$0.00` extra spend; NEVER `agy`, NEVER Llama 4, NEVER pay-per-call `pi:*`):
1. **`astra_codex|H1`:** Judge LLM `gpt-6-astra` (`model_reasoning_effort="medium"`), harness `Codex CLI` (`--sandbox read-only`), Vals plan (`CODEX_HOME=~/.codex-vals` on Mac).
2. **`grok47_cli|H1`:** Judge LLM `grok-4.7`, harness `Grok CLI` (`--no-plan --disable-web-search`), Personal Grok subscription (`~/.grok` session auth on Mac).
3. **`opus55_claude|H1`:** Judge LLM `claude-opus-5-5`, harness `Claude Code CLI` (`--tools ''`), Vals/Stanford plan via `plan-rr --experiment` on `skampere1` (`vals-claude-opus` / `stanford-claude` only).

## Cost estimate
`$0.00` extra charges across Brando's included subscriptions (`vals-codex`, `personal-grok`, `vals-claude-opus`/`stanford-claude`; exact API-equivalent token counts logged from CLI receipts). Zero paid-per-call APIs.
