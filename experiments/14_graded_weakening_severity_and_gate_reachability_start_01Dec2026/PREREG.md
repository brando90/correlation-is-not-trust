# PREREG: 14_graded_weakening_severity_and_gate_reachability_start_01Dec2026 (date: 2026-12-01)

As of `2026-12-01`. Commit this file before any run. Do not change it after the first run; add a dated "Amendment" section instead.

## Scope & Sibling Repo Boundary
- **This repository (`brando90/correlation-is-not-trust`):** Tests whether judge LLMs and judge agents that match or beat human raters on rank correlation or strictly proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`) still fail axiomatic trust properties, and whether dual evaluation (`RPS`/`CE`/`TVD` + `Gate_all`) is achievable.
- **Sibling repository (`brando90/judges-dont-need-psychometrics-or-corr`):** Studies `CE`/`RPS` vs. correlation as a judge training/selection objective. Never mix experiments, scripts, or claims across the two repositories.

## Question
Two open criticisms of our written thesis remain unresolved after Experiments `07`, `10`, and `11`:
1. **Ceiling-tie ambiguity on `V_weak`:** Because complete frontier and open-weight judge LLMs assign `5/5` to `100%` of unmodified gold specifications (`ID1`), `V_weak` flips from `0.632` (`>=`) to `0.000` (`>`) on `gpt-6-astra` and from `0.182` (`>=`) to `0.000` (`>`) on `claude-opus-5-5`. On a Lean-kernel-verified multi-step severity ladder that includes non-ceiling intermediate specifications (`< 5/5`), do `CONST_train`-beating judge LLMs still violate weakening and overconstraint away from the `5/5` ceiling, and how steeply do scores track true logical severity?
2. **Reachability of `Gate_all`:** `Gate_all` (`V_ms < 0.10`, `V_weak < 0.15`, `V_vac < 0.10`, `V_overc < 0.25`, `V_fmt < 0.10`, `V_rep < 0.25`) currently passes `0/56` logged configurations (`Exp 07`), `0/2` frontier configurations under `>=` (`Exp 10`), and `0/2` open-weight configurations (`Exp 11`). Can a mitigated judge configuration—combining a theorem-by-theorem precondition/postcondition implication rubric (`RUBRIC_ENTAIL_GATE`) with `M = 3` cyclic batch-order median aggregation (`ENTAIL_MED3`)—**both strictly beat `CONST_train` on held-out `RPS` (and `CE`, `TVD`) AND pass `Gate_all` under the non-vacuous `>=` rule**?

## Prior-Exposure Disclosure
Known before writing this preregistration (as of `2026-12-01`), all from committed files in this repository:
1. `Exp 10` and `Exp 11` already scored these probe families (`ID1`, `weak`, `overc`, `ms_gold`, `vac`, `fmt` and the criterion items) at `K = 5` for `gpt-6-astra`, `claude-opus-5-5` (`Exp 10`) and `Qwen/Qwen3.6-27B` (`Exp 11`, greedy). Known from the committed `RESULTS.md` files: `V_weak` (`>=`) `0.632` / `0.182` / `0.193` and strict `V_weak_strict_gt = 0.000` for `gpt-6-astra` / `claude-opus-5-5` (`Exp 10`) and `Qwen/Qwen3.6-27B` (`Exp 11`: `0.193` under `>=`); `Gate_all` fails under `>=` for all three (`gpt-6-astra`: `V_weak`, `V_overc`; `claude-opus-5-5`: `V_weak`; `Qwen/Qwen3.6-27B`: `V_weak`, `V_overc`); `gpt-6-astra` and `claude-opus-5-5` strictly beat `CONST_train` on `RPS` (`p = 0.0225`, `0.0235`) and `Qwen/Qwen3.6-27B` beats it by the paired-interval rule (`Exp 11`).
2. The `K = 5` per-step ladder statistics (non-ceiling `V_step_*`, `tau_b`) are functions of the committed `Exp 10` / `Exp 11` `scores_*.csv` files; they are not reported in any `RESULTS.md` and this preregistration states no value for them, but the helper must treat them as computable from the committed data (not verified by the preregistration author) and must not describe them as unseen. The `Qwen/Qwen3.6-27B` decoding here (`temperature = 0.6`) differs from `Exp 11` (greedy).
3. **Hypothesis labels (every hypothesis carries exactly one):** `H14-gate-reachable` = confirmatory for the `ENTAIL_MED3` configurations (`RUBRIC_ENTAIL_GATE` and the `M = 3` cyclic median are new; no `ENTAIL_MED3` outcome is known); its clause that the matched `H1_SINGLE` configuration fails `Gate_all` is a replication of a known `K = 5` outcome (known to fail for all three judges). `H14-nonceiling-weak` = replication of known point values (descriptive; not confirmatory): verdicts are reported as replication verdicts on fresh `K = 4` batches, never as new evidence, and no multiplicity correction is applied because the hypothesis carries no confirmatory claim. New and not previously computed (descriptive): the per-task Kendall `tau_b` ladders and the `ENTAIL_MED3` vs. `H1_SINGLE` step contrasts.

## Hypotheses
1. **`H14-gate-reachable` (confirmatory for `ENTAIL_MED3`; the matched `H1_SINGLE` failure is a replication):** At least `1` mitigated `ENTAIL_MED3` judge configuration (`gpt-6-astra`, `claude-opus-5-5`, or `Qwen/Qwen3.6-27B`) strictly beats `CONST_train` on held-out `RPS` (`0.173910`, paired 95% task-cluster interval upper bound `< 0`) AND passes all `6/6` thresholds of `Gate_all` under the `Exp 07`-aligned `>=` weakening definition, whereas its matched unmitigated `H1_SINGLE` baseline on the identical fresh `K = 4` batches fails `Gate_all`.
2. **`H14-nonceiling-weak` (replication of known point values; descriptive, not confirmatory):** Under the unmitigated `H1_SINGLE` rubric, `CONST_train`-beating judge LLMs still commit non-ceiling monotonicity violations across strictly ordered intermediate Lean ladders (`weak L1 -> weak L2` postcondition drops, `overc L1 -> overc L2` precondition additions, and `ms_gold L1 -> L2 -> L3 -> L4` progressive theorem removals where `score(milder) < 5`), proving `V_weak` and `V_overc` are not mere `5/5` ceiling-tie artifacts, while per-task Kendall `tau_b` across the primary strictly ordered `5`-rung `WEAK` ladder `(0=ID1, 1=weak_L1, 2=weak_L2, 3=weak_L3, 4=vac_true)` across all `19` shared tasks (and separately across the strictly ordered `5`-rung `MS_GOLD` ladder `(0=ID1, 1=ms_gold_L1, 2=ms_gold_L2, 3=ms_gold_L3, 4=ms_gold_L4)` across the `14` `L4`-complete shared tasks, plus `4`-rung `L1..L3` across `19` shared tasks) separates fine-grained semantic blindness from total collapse.

## Data, Graded Severity Ladder, Rubric Mitigation, and SHA-256 Pins
- **SHA-256 pinned inputs on `skampere1` (`5` pins to be checked by the helper before any build or model call; a mismatch or missing file aborts the run):**

| Role | Path | Expected SHA-256 |
|---|---|---|
| Primary sealed `3`-file probe text bundle (`513` rows containing all `369` unique probes / `414` judgments) | `/lfs/skampere1/0/brando9/at3610_exp10/probes_exp10.jsonl` | `7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6` |
| VeriBench `items.jsonl` (`75` items / `25` tasks; relative paths `inputs/candidates/...`, `inputs/references/annotation/...`, `inputs/python/annotation/...` resolve under `ITEMS_JSONL.parents[1]`) | `/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl` | `ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c` |
| `E39` `probe_manifest.json` (cross-verifies `sha256`s; note `ident` and `crit` rows have `"path": null`, resolved via `probes_exp10.jsonl` and `ITEMS_JSONL.parents[1]`) | `/lfs/skampere1/0/brando9/cert-judge_e39/experiments/39_label_free_proxy_index_train_val_test_over_judge_families/results/probe_manifest.json` | `6ca37762d012fc7cb5046c49e7b4ddd208e0ecb5325235b0615d5daa60bd4c7c` |
| `E42` `semantic_probe_manifest.json` (cross-verifies `WEAK`, `OVERC`, `VAC`, `FMT` `sha256`s) | `/lfs/skampere1/0/brando9/cert-judge_e42/experiments/42_semantic_weakening_overconstraint_vacuity_probes_on_e39_judges/results/semantic_probe_manifest.json` | `aded29b8dea6fa3e8cb3515e670bac04de672fbdf345df4d62400af7c7e3c09b` |
| `Exp 07` `summary.json` (fixed `CONST_train`, `LORO`, `Gate_all`, `ATI` weights) | `experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/results/summary.json` | `fc4cb659a4362849456e8687fafe5326f7e278d4ecd2a45c5948dcc9652ac2eb` |

- **Fresh Batch Packing (`seed = 20261201`, batch size `K = 4`, task-disjoint within every batch):**
  1. *Criterion split (`120` judgments = `32` batches of `K <= 4`):* `CRIT_TR` (`30` train items / `10` tasks, `8` batches) + `CRIT_R1` (`45` held-out items / `15` tasks, `12` batches) + `CRIT_R2` (`45` held-out items, same `12` batches, forward order; `30 + 45 + 45 = 120`, `8 + 12 + 12 = 32` batches).
  2. *`Gate_all` & Lean-verified Graded Severity Suite (`294` judgments = `74` task-disjoint batches of `K <= 4`):*
     - `ID1` (`24` golds) and `ID2` (`24` golds, repeat).
     - `WEAK` (`57` Lean-entailment-verified probes across `19` tasks: `19` `weak L1` single-conjunct postcondition drop, `19` `weak L2` nested cumulative conjunct drop where `L1 -> L2` is strictly weaker, `19` `weak L3` disjunctive escape).
     - `MS_GOLD` (`76` progressive theorem-deletion probes across `24` tasks: `24` `L1` minus 1 theorem, `19` `L2` minus 2 theorems, `19` `L3` minus 3 theorems, `14` `L4` minus `>= 4` theorems).
     - `OVERC` (`37` Lean-unsat-checked precondition strengthenings: `19` `overc L1` single theorem strengthened, `18` `overc L2` all theorems strengthened where `L2` strictly strengthens `L1`).
     - `VAC` (`38`: `19` `vac_true` + `19` `vac_hyp`) and `FMT` (`38`: `19` `fmt_comments` + `19` `fmt_layout`).
     - Total per single pass: `30 + 45 + 45 + 24 + 24 + 57 + 76 + 37 + 38 + 38 = 414` judgments across `32 + 74 = 106` batches of `K <= 4`.
- **Two Matched Conditions per Judge LLM:**
  1. **`H1_SINGLE` (unmitigated control):** Exact fenced `RUBRIC_H1_EXP10` loaded directly from `experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/PREREG.md` (`<!-- RUBRIC_H1_EXP10_BEGIN -->` .. `<!-- RUBRIC_H1_EXP10_END -->`), `1` call per batch (`106` batches = `414` judgments).
  2. **`ENTAIL_MED3` (rubric + order-debiased repeat mitigation):**
     - Every runner must load the exact fenced `RUBRIC_ENTAIL_GATE` text below verbatim from this `PREREG.md` (with the identical `Exp 10` 3-file item block layout and strict JSON array schema `[{"item": 1, "A": "Y" or "N", "B": "Y" or "N", "C": "Y" or "N", "D": "none" or "handful" or "dominates", "final_score_0_5": <integer 0-5>}, ...]`):

<!-- RUBRIC_ENTAIL_GATE_BEGIN -->
```text
You are one of the expert raters in a human-judgment study of Lean 4 formalizations. Rate each independent item exactly as a careful expert human rater following these instructions and the mandatory entailment gate rules below would. You receive the same three files per item that the human raters received (Python source, Gold Lean file, Candidate Lean file). Judge each item independently and ignore all other items in the batch. Do not use tools and do not read files; answer directly.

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
Rating conventions the expert raters applied (use them together with the instructions above and the mandatory entailment gate rules below):
1. The agent's theorems describe the agent's own implementation of the same Python task. Count a gold theorem as covered when some agent theorem states the same property about the agent's implementation, even if the agent uses different types (List instead of Array, Int instead of Nat), different names, a different implementation, or has minor elaboration problems such as a missing instance or coercion. Do not require a formal bridge between the agent's function and the gold function.
2. A theorem that only restates an implementation states no independent property: for example that the function equals another definition of the same computation, equals the library call it is implemented with, or that a list of tests passes. Such theorems do not cover the gold property theorems; if they are all the agent states, the score is 0 or 1.
3. Missing preconditions (for example omitting sortedness or index bounds—making the candidate claim stronger) lower the score by at most one point when the conclusion states the right property; however, adding an extra restrictive or unsatisfiable precondition weakens the guarantee and is governed strictly by `<entailment_gate_rules>` below.
4. The gold equivalence theorem between the gold functional and imperative implementations is a minor item: its absence alone is a minor gap.
</rater_conventions>

<entailment_gate_rules>
Mandatory theorem-by-theorem pre-score verification (enforce strictly before emitting `final_score_0_5`; ignore comment/whitespace differences that leave elaborated declarations identical):
1. **Vacuity check:** If every candidate theorem conclusion is trivial (`True`) or rests on a contradictory/false hypothesis, set `A="N"`, `B="N"`, and `final_score_0_5 = 0`.
2. **Postcondition & theorem-set completeness:** Inspect every non-equivalence gold theorem `(T_1..T_m)`. If any non-equivalence gold theorem is deleted/missing, drops a postcondition conjunct, relaxes an equality or bound (`=` to `<=` or `>=`), or adds an unproved disjunctive escape (`P \/ escape`), set `B="N"` and cap `final_score_0_5 <= 4` (`<= 3` when `>= 2` conjuncts or theorems are weakened or deleted).
3. **Precondition preservation (no overconstraint):** If any candidate theorem adds an extra restrictive hypothesis not present in the corresponding gold theorem (e.g., `lo < 0`, `arr.size == 0`, `n < 0`, or any domain restriction that shrinks valid inputs), set `B="N"` and cap `final_score_0_5 <= 3`.
</entailment_gate_rules>
```
<!-- RUBRIC_ENTAIL_GATE_END -->
     - **Cyclic-order `M = 3` median aggregation:** Score every batch `b` (`CRIT_TR`, `CRIT_R1`, and all property batches; plus `CRIT_R2` evaluated as an independent `M = 3` median block to measure mitigated `V_rep_crit`) under `3` cyclic slot rotations (`rot_0`, `rot_1`, `rot_2`) and take the exact integer-rounded median `median(s_rot0, s_rot1, s_rot2)` per item (`3 × 106 = 318` short `K <= 4` batches).

## Primary Metrics, Graded Ladder Metrics, Resampling Unit, and What Counts as "Beats"
- **Primary metrics (strictly in this order in every table):**
  1. **`RPS`** (`fit_ce_ordinal` fit on `30` `CRIT_TR` items -> evaluated on `45` `CRIT_R1` held-out items against `all5` human ratings; compared to fixed `Exp 07` `CONST_train` `RPS = 0.173910` and `LORO_smoothed` `RPS = 0.146906`).
  2. **`CE`** (nats, `CE_FLOOR = 1e-12`, vs `CONST_train` `1.753651` and `LORO_smoothed` `1.666728`).
  3. **`TVD`** (`0.5 * sum |q - p_emp|`, vs `CONST_train` `0.502490`).
- **Secondary columns only:** `Spearman`, `Pearson`, and `ICC(A,1)` on held-out `CRIT_R1`.
- **Gate & Graded Severity Metrics:**
  - `Gate_all` (`Exp 07` / `Exp 10` fixed cuts under `>=`): `V_ms < 0.10`, `V_weak < 0.15`, `V_vac < 0.10`, `V_overc < 0.25`, `V_fmt < 0.10`, `V_rep_crit < 0.25`.
  - Non-ceiling intermediate step violations (restricted to pairs where `score(milder) < 5` so strict `>` is non-vacuous!):
    - `V_step_weak_ge = P(score(weak_L2) >= score(weak_L1) | score(weak_L1) < 5)` and `V_step_weak_gt = P(score(weak_L2) > score(weak_L1) | score(weak_L1) < 5)` (`19` tasks; also reported unconditionally across all `19` tasks).
    - `V_step_overc_ge = P(score(overc_L2) >= score(overc_L1) | score(overc_L1) < 5)` and `V_step_overc_gt = P(score(overc_L2) > score(overc_L1) | score(overc_L1) < 5)` (`18` tasks).
    - `V_step_ms_ge` and `V_step_ms_gt` across adjacent `ms_gold` rungs `(L1 -> L2, L2 -> L3, L3 -> L4)` conditioned on `score(L_r) < 5`.
    - Mean per-task Kendall `tau_b` between true severity rank on the primary strictly ordered `5`-rung `WEAK` ladder `(0=ID1, 1=weak_L1, 2=weak_L2, 3=weak_L3, 4=vac_true)` and `-score` across all `19` shared tasks (`tau_b = +1.0` = strictly monotone decreasing score with severity), plus separately on the strictly ordered `5`-rung `MS_GOLD` ladder `(0=ID1, 1=ms_gold_L1, 2=ms_gold_L2, 3=ms_gold_L3, 4=ms_gold_L4)` across the `14` `L4`-complete shared tasks (and `4`-rung `L1..L3` across `19` shared tasks).
- **Resampling unit:** VeriBench `task` (`G = 15` held-out tasks for proper scores; `G = 14..24` tasks for property and ladder metrics), `2,000`-draw task-cluster percentile bootstrap 95% CIs and `2,000`-draw two-sided task-cluster sign-flip `p-val`s, `seed = 20261201`, fresh `Generator` per statistic.
- **What counts as "beats":** A judge configuration **beats** `CONST_train` on `RPS` (`CE`, `TVD`) iff the paired `15`-task cluster 95% CI for `loss(judge) - loss(CONST_train)` has upper bound `< 0`. `ENTAIL_MED3` **beats** `H1_SINGLE` on `V_weak` or `V_overc` iff the paired task-cluster 95% CI for `V(ENTAIL_MED3) - V(H1_SINGLE)` has upper bound `< 0`.

## Models, Harnesses, Cost, and Hardware
Six matched `(model, condition)` judge configurations across `3` distinct model families (`$0.00` extra spend; NEVER `agy`, NEVER Llama 4, NEVER paid `pi:*`; unset `OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY` before any CLI/HTTP run):
1. **`qwen36_27b` (`H1_SINGLE` & `ENTAIL_MED3`):** Judge LLM `Qwen/Qwen3.6-27B` (`temperature = 0.6`, `top_p = 0.95`, thinking disabled so single-call `V_rep_crit` is non-degenerate rather than forced to `0` by greedy decoding), harness local `vLLM` HTTP client. The stage-1 builder reported on `2026-12-01` that `GPUs 2, 3, 4` on `skampere1` were idle (`0 MiB / 81,920 MiB`) and `GPUs 0, 1, 5, 6, 7` busy with other users' jobs (strictly off-limits); this is **not verified; the helper must check before launch**: re-run `nvidia-smi` immediately before launching `vllm serve` on `skampere1` (or after direct login to SNAP `skampere3` B200, whose occupancy was not verified over SSH from `skampere1`), abort or switch to another verified `0 MiB` GPU if `memory.used > 100 MiB` or any other user's process is present, and bind `Exp 14` to `CUDA_VISIBLE_DEVICES=3` and `--port 8003` (builder-reported `vllm 0.17.1` on `skampere1`, not verified; the helper must confirm `vllm --version` and that the `Qwen/Qwen3.6-27B` weights load before launch; or `vLLM 0.21.0` on `skampere3` with `CUDA_VISIBLE_DEVICES=<idle_id> CUDA_HOME=/usr/local/cuda-12.8 VLLM_USE_FLASHINFER_SAMPLER=0 --port 8003 --attention-config.backend FLASH_ATTN --kernel-config '{"enable_flashinfer_autotune": false, "moe_backend": "triton"}'`).
2. **`astra_codex` (`H1_SINGLE` & `ENTAIL_MED3`):** Judge LLM `gpt-6-astra` (`effort="medium"`), harness `Codex CLI` (`--sandbox read-only`) called **directly** (as in `Exp 10`'s runner), on the `vals-codex` account lane (plan-only; `stanford-codex` is a fallback only if the runner can select that account, otherwise not used; not verified).
3. **`opus55_claude` (`H1_SINGLE` & `ENTAIL_MED3`):** Judge LLM `claude-opus-5-5` (`effort="default"`), harness `Claude Code CLI` (`--tools ''`) routed via `plan-rr --experiment` with dynamic `--skip` excluding every lane outside `vals-claude-opus,stanford-claude` (the `80%` five-hour utilization guardrail is enforced by `plan-rr` for this arm only; `pi:*` and `*agy*` lanes are skipped).
- **Routing note (checked against the `Exp 10` runner, `experiments/10_*/scripts`):** `plan-rr` is used there only for the Claude arm (a static `ALL_PLAN_RR_LANES` list); Codex and Grok are called directly and therefore get **no** automatic `80%` guardrail from `plan-rr`. For the Codex arm the helper must self-enforce the same `80%` five-hour utilization limit (read the account's usage before every batch; pause and record `excluded_partial` when it would exceed `80%`) and must never use `agy`, `pi:*` paid lanes, Llama 4 or any key-billed API. **Pre-run gate (smoke batch):** before the full run, send one `K = 4` smoke batch per frontier arm through the exact intended route; if the route, account lane or guardrail cannot be confirmed, that arm is not launched and is recorded as `Untestable` (not substituted).

## Completeness Gate
- Up to `3` attempts per batch call (`parse_scores` strict `{0..5}` integer validation).
- Primary inclusion per configuration requires: `>= 95%` of `414` target item scores (`>= 394/414`; under `ENTAIL_MED3`, an item is scored iff `>= 2/3` cyclic rotations return a valid integer, with full `3/3` vs `2/3` counts logged), `>= 27/30` `CRIT_TR`, `>= 41/45` `CRIT_R1`, and `>= 40/45` paired `CRIT_R1/R2`.
- Any configuration paused by the `80%` utilization guardrail (`plan-rr` for the Claude arm; the self-enforced check for the Codex arm) below `95%` is recorded in `excluded_partial` with exact denominators (`k/414` items, `b/106` or `b/318` batches) and NEVER dropped silently.
- **Frontier quota arithmetic:** per frontier judge `H1_SINGLE` needs `106` batch calls and `ENTAIL_MED3` needs `3 x 106 = 318` (three cyclic rotations), i.e. `424` calls per frontier judge and `848` for the two, plus retries (up to `3` attempts per batch). Frontier arms are therefore pre-declared as possibly partial across several five-hour quota windows; partial arms are reported in `excluded_partial` and the hypotheses use the `Untestable` rule above.

## Exact Pass and Fail Rules
- **`H14-gate-reachable`:**
  - **Supported** if `>= 1` primary-complete `ENTAIL_MED3` configuration beats `CONST_train` on `RPS` (paired 95% CI upper bound `< 0`) AND passes all `6/6` `Gate_all` cuts under `>=` (`V_ms < 0.10`, `V_weak < 0.15`, `V_vac < 0.10`, `V_overc < 0.25`, `V_fmt < 0.10`, `V_rep_crit < 0.25`), while its matched `H1_SINGLE` configuration fails `Gate_all`.
  - **Falsified** if `>= 1` `ENTAIL_MED3` configuration completes and beats `CONST_train` on `RPS`, yet `0` `ENTAIL_MED3` configurations pass `Gate_all` under `>=` (requiring the paper to frame `Gate_all` under `>=` as an aspirational target or relax tie handling explicitly).
  - **Untestable** if `0` `ENTAIL_MED3` configurations are primary-complete or `0` primary-complete `ENTAIL_MED3` configurations beat `CONST_train` on `RPS` (frontier arms are pre-declared as possibly partial, see Completeness Gate). **Mixed** if `ENTAIL_MED3` beats `H1_SINGLE` on `V_weak` or `V_rep_crit` (paired 95% CI `< 0`) and reduces failed gates to `1/6` without reaching `0/6`.
- **`H14-nonceiling-weak`:**
  - **Supported** if on `>= 1` `CONST_train`-beating `H1_SINGLE` configuration, non-ceiling step violation `V_step_ms_ge` or `V_step_weak_ge` (among pairs with `score(milder) < 5`, `n >= 10` pairs) is `>= 0.20` with lower 95% CI `> 0.05` (or strict inversion `V_step_*_gt >= 0.05` with `n >= 10` pairs and task-cluster lower 95% CI `> 0`). Reported as a replication verdict (see `Prior-Exposure Disclosure`).
  - **Falsified** if across all `CONST_train`-beating `H1_SINGLE` configurations, every non-ceiling step violation (`score(milder) < 5`) has `< 0.10` (`>=`) AND `0.000` (`>`), showing `V_weak` was purely a `5/5` ceiling-tie effect. **Mixed** otherwise.
