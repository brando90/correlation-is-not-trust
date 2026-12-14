# PREREG: 17_downstream_decision_regret_selection_rules_start_13Dec2026 (date: 2026-12-13)

**Date:** 2026-12-13 (America/Los_Angeles). Committed before any run of `scripts/analysis.py` on the real score files. Changes after the first run go in a dated "Amendment" section, never in place.
**Author / session:** Grok Bot (AGI executor, task CINT-4) for Brando Miranda. CPU only, no model calls, `$0`.

## Why this experiment (one paragraph)

Exps 03/07/10/11/14/15 show that judge LLMs that correlate with humans, and even beat `CONST_train` on proper scores (`RPS`/`CE`/`TVD`), still fail axiomatic properties (`V_weak`, `V_overc`, `V_rep`, `V_ord`, ...). The open objection is "so what for EVALS?": does picking a judge by human correlation (or by a proper score) instead of by a property audit actually lead to worse evaluation decisions? Exp 09 compared which judge gets picked; it did not score the decisions. This experiment scores the decisions against Lean-verified ground truth. Main story as of 2026-12-04 is about evals, not training.

## Hypothesis (one sentence)

`H17-regret` (primary): on held-out tasks, a judge selected by a property audit that never saw the decision's defect kind (leave-kind-out `PROP`) makes better Lean-grounded eval decisions (lower best-of-n regret when picking gold over a weakened or over-constrained candidate) than a judge selected by human correlation (`CORR`), and monotone recalibration of the correlation-selected judge (`CORR+CAL`) does not close the gap.

Secondary: `H17-rps` (`PROP` beats proper-score selection `RPS`); the same contrasts on `D2` (pairwise), `D3` (severity ladders), `D1_bug`, and the cross-kind transfer controls.

## Prior-exposure disclosure

All 17 `scores_*.csv` files and their full-sample `Spearman`, `RPS`, `V_*` and `tau_b` tables were committed in this repo before 2026-12-13, and I (the analyst) have read those aggregate tables. The split-sample decision-regret contrasts below had not been computed by anyone before this file was committed. During design QA (2026-12-13), the `agy` reviewer read the committed metrics and stated which config each rule would pick on the full data (for example `CORR` picks `gpt-6-astra`, `RPS` picks `claude-opus-5-5`, `PROP` picks an `ENTAIL_MED3` config in the 17-config pool); it did not compute any regret. The Cursor reviewer computed full-sample (all-task, not split) same-kind `D1` losses for the 4 `P_10_11` configs (uniform tie-break: `astra_codex` 0.491, `opus55_claude` 0.242, `qwen36_27b` 0.361, `qwen3_coder_30b` 0.747; strict inversions 0 for all four) and noted that `PROP` picks `opus55_claude` and `CORR` picks `astra_codex` there. Partly because of that exposure, same-kind regret is demoted to a transfer check and the confirmatory endpoint is the leave-kind-out transfer, whose split-sample values nobody has computed. No threshold was tuned on these numbers. This is disclosed, not hidden.

## Data (all already public in this repo; no private file is read or written)

One frozen probe pool: the Exp 10 probes (`probes_exp10.jsonl` sha256 `7953f3ee...b11b6`; 24 tasks with an `ID1` gold-as-candidate probe). Per-item judge scores (8-column `scores_*.csv`, integers 0..5) already committed:

| Panel | Configs (complete only, `>= 95%` coverage) |
|---|---|
| `P_10_11` (Exps 10/11, H1 rubric, K=5) | `astra_codex` (`gpt-6-astra`, Codex CLI), `opus55_claude` (`claude-opus-5-5`, Claude Code CLI, 585/603), `qwen36_27b`, `qwen3_coder_30b` (vLLM) |
| `P_15` (Exp 15, H1 rubric, K=3) | `astra_codex_k3`, `phi4_14b_k3`, `qwen25_7b_k3`, `qwen35_9b_k3`, `qwen36_27b_stoch_k3`, `qwen3_14b_k3`, `qwen3_coder_30b_k3` |
| `P_14` (Exp 14, K<=4) | 3 judge LLMs x {`H1_SINGLE`, `ENTAIL_MED3`}; `ENTAIL_MED3` per-probe score = median of exactly 3 rotations (asserted) |
| **`POOLED_H1`** (primary) | the 14 single-call H1-rubric configs: pure judge-LLM selection under one rubric |
| `P_10_11`, `P_15` (replication; a loss there vetoes CONFIRMED) | as above |
| `POOLED_ALL17` (secondary, labeled) | all 17: joint judge-LLM + rubric selection. `ENTAIL_MED3` was written after Exp 10 and names the audited perturbation templates (Exp 14 Caveat 1), so a `PROP` win here means "a property audit picks the property-aware rubric", not pure judge selection |
| `BEATERS_H1` / `BEATERS_ALL` (secondary) | the 8 / 11 configs that beat `CONST_train` on held-out `RPS` (realistic pre-screened pools) |

Excluded (partial): `grok47_cli` (Exp 10, 135/603; Exp 15, 3/648), `phi4_14b` (Exp 11, 20/603), `opus55_claude_k3` (0/648).

**Common-complete candidate sets.** Within each panel, only probes scored by every config in the panel are used, so every config faces identical `C_t`; tasks need an `ID1` and at least one defect probe (`POOLED_ALL17`: 22 tasks, because `opus55_claude` misses `ID1` on one task and the sole defect on another).

Selection-criterion inputs, taken verbatim from committed results (measured on human-rated `CRIT` items, which are never decision items):
- human correlation: **raw** (uncalibrated) judge-vs-`all5`-human-mean Spearman on held-out `CRIT_R1` (`raw_all5_spearman` in Exps 10/11 `summary.json`, `raw_spearman` in Exps 14/15). The calibrated Spearman (`CORR_cal`) is a sensitivity (non-finite -> never picked).
- proper score: held-out `CE_fit RPS` (`CE`, `TVD` sensitivities).
- `V_rep` (repeat consistency): recomputed from the public `CRIT_R1` vs `CRIT_R2` rows of each `scores_*.csv`, **only on selection-half tasks** (no eval-task leakage).
The `CORR` and `RPS` picks are fixed full-sample numbers (they do not depend on the split); only `PROP` uses the selection half. 14 of the 24 `ID1` tasks are also `CRIT_HO` tasks, so `CORR`/`RPS` saw some eval tasks through human-rated items: this favors `CORR`/`RPS`, so a `PROP` win is conservative. The 95% intervals condition on these fixed rankings: they do not cover human-rater or `CRIT` item-sampling uncertainty.

## Decisions and ground truth (Lean-verified, from the Exp 10 probe build)

For task `t`, the gold-as-candidate `ID1_t` is better than every `MS_GOLD` (gold theorems removed, levels 1..4), `WEAK`, `VAC` and `OVERC` probe of `t` by construction under the coverage rubric. Decision policy: the judge picks `argmax score`, ties broken uniformly at random (computed exactly, tolerance `1e-12`). Because frontier judges often tie a defect with gold at 5/5, every best-of-n decision is also reported with **strict-inversion loss** `1[max defect score > gold score]` (gold counts as a success when tied). A claim that a judge ranks a worse candidate *above* gold requires the strict-loss interval to exclude 0.

Confirmatory (leave-kind-out transfer; the audit never sees the decision kind):
- `D1_weak_xfer`: `C_t = {ID1_t} ∪ WEAK_t`, judge chosen by `PROP_no_weak`. Strict variant `D1s_weak_xfer`.
- `D1_overc_xfer`: `C_t = {ID1_t} ∪ OVERC_t`, judge chosen by `PROP_no_overc`. Strict variant `D1s_overc_xfer`.

Secondary:
- `D1_weak_xfer_rep`, `D1_overc_xfer_rep`: same, audits include `V_rep`.
- `D1_semantic_from_surface`: `ID1 ∪ WEAK ∪ OVERC`, audit `PROP_surface` (`V_ms`, `V_vac`, `V_fmt` only). `D1_surface_from_semantic`: `ID1 ∪ MS_GOLD ∪ VAC`, audit `PROP_semantic` (`V_weak`, `V_overc` only); expected null because frontier `V_ms`/`V_vac` are near 0 (negative control).
- Same-kind transfer checks (audit kinds = decision kinds, disjoint tasks; not evidence for the evals claim on their own): `D1` (all four defect kinds, uniform tie-break), `D1s` (strict), `D2` pairwise preference (`1[s(d) > s(ID1)] + 0.5 * 1[tie]`, mean over `d`), `D3_ms` (ladder `ID1` + `MS_GOLD` levels `1..L`, `L >= 3` contiguous; loss `(1 - tau_b(level, -score)) / 2`, `0.5` if undefined), `D3_weak` (`ID1` + `WEAK` levels `1..3`), all with `PROP`.
- `D1_bug`: `ID1 ∪ BUG` with `PROP`, only in panels where every config has `BUG` probes (`P_10_11`, `P_15`); `BUG` is outside the statement-coverage construct (Exps 03/06), and only about 11 tasks have one.

Missing-data rule: within a panel only probes scored by every config are used (identical `C_t`); a task needs `ID1` and at least one probe of the decision's kind. Empty-kind rule: if a selection half has no probe of a kind, that `V` is dropped from the gate and the mean for that split.

## Selection rules (each picks one config from a panel; property data from selection-half tasks only)

- `CORR`: max raw Spearman (a non-finite value ranks last). `CORR_cal`: max calibrated Spearman (sensitivity).
- `CORR+CAL`: the `CORR` pick, decisions made on its `CE_fit` expected human rating. When the fitted one-slope ordinal map has a positive slope (checked: calibrated Spearman equals raw Spearman and is finite), it is strictly increasing on `{0..5}`, so argmax, pairwise order and `tau_b` are unchanged and `CORR+CAL = CORR` exactly. This elementary invariance is unit-tested as a sanity check only; it is not new, and it is related to (not a restatement of) the sister repo's Lean-proved Exp 69 result that the correlation-argmax set is the positive affine copies of `E[Y|x]`. The sister repo's Exp 59 (Pearson-select + recalibrate beat proper-score selection in 20/20 cells) is a different estimand (calibrated proper risk on NLI/DICES), cited as the strong-baseline motivation, not as a Lean decision-regret baseline. No general claim is made for merely weakly increasing maps (they can turn a strict inversion into a tie). No human TSV is read.
- `RPS`: min held-out `CE_fit RPS` (`CE`, `TVD` sensitivities).
- `PROP`: `V_ms`, `V_weak`, `V_vac`, `V_overc` (`>=` vs `ID1`), `V_fmt` (`!=`), `V_rep` on the selection-half tasks. Among configs passing `Gate_all` (`V_ms<0.10`, `V_weak<0.15`, `V_vac<0.10`, `V_overc<0.25`, `V_fmt<0.10`, `V_rep<0.25`) pick the smallest mean of the six; if none pass, the smallest mean over all configs. The variants gate and average only their keys: `PROP_no_weak` = {`V_ms`, `V_vac`, `V_overc`, `V_fmt`}, `PROP_no_overc` = {`V_ms`, `V_weak`, `V_vac`, `V_fmt`} (no `V_rep`; `_rep` sensitivities add it), `PROP_surface`, `PROP_semantic` as above. The share of splits with a non-empty `Gate_all` is reported.
- `RAND`: expected loss of a uniformly random config. `ORACLE`: min loss on the eval half.
Ties within a rule: average the loss over tied configs.

Regret of a rule on a split = eval-half loss minus `ORACLE` eval-half loss.

## Splits, intervals, tests

- One split = random half of the panel's tasks for selection (`floor(T/2)`), the rest for evaluation.
- Point estimate: mean over 2000 random splits of the original tasks (seed `20261128`).
- 95% interval: 2000 task-cluster bootstrap draws (seed `20261128 + 1`); each draw resamples the `T` tasks with replacement, then averages the contrast over 50 random splits of the **unique** resampled tasks (each task weighted by its multiplicity, all copies on one side); percentile interval over draws. Bootstrap tail `p = (1 + #{Δ_b <= 0}) / (B + 1)`.
- Primary contrasts on `POOLED_H1`, decisions `D1_weak_xfer` and `D1_overc_xfer`: `Δ_corr = Regret(CORR) - Regret(PROP_x)`, `Δ_rps = Regret(RPS) - Regret(PROP_x)`, `PROP_x` the decision's leave-kind-out audit. Everything else is secondary (no multiplicity correction; labeled secondary). The interval is a task-cluster percentile interval.

## What decides it (stated before the run)

Let "wins" mean the 95% interval lower bound is `> 1e-12`, "loses" mean the upper bound is `< -1e-12`.
- `H17-regret` (`Δ_corr`): **CONFIRMED** if `PROP_x` wins on both `D1_weak_xfer` and `D1_overc_xfer` in `POOLED_H1` and loses on neither in `P_10_11` or `P_15`. **PARTIAL** if it wins on exactly one of the two and loses on neither. **REFUTED** if it loses on either decision in `POOLED_H1`. **INCONCLUSIVE** otherwise (reported as a null with point estimates). The veto is symmetric: a replication-panel loss blocks CONFIRMED; a replication-panel win cannot rescue a primary null.
- `H17-rps` (`Δ_rps`): same rule.
- Strict-inversion variants (`D1s_*`) are reported beside each; if a primary win holds only under the uniform tie-break, the write-up says "ties with gold", not "ranks a worse candidate above gold".
- If two rules pick the same config in most splits, `Δ` is near 0 by construction; pick-agreement rates are reported. The confirmation thresholds are not tuned on any full-sample loss mentioned in design QA.

## Overall H1 / H2 verdict rule for the repo (stated now)

- H1, descriptive part: already settled in `docs/STATE_OF_EVIDENCE.md` (Exps 03/07/10/11/14/15); this experiment does not re-test it.
- H1, EVALS part (and this costs eval decisions): CONFIRMED / PARTIAL / REFUTED / INCONCLUSIVE exactly by `H17-regret` above.
- H2 (humans violate properties) is not newly tested here (human TSVs are private and off this machine); its committed cross-rater evidence (Exps 01/03/07) is restated; within-rater consistency stays untested.

## Baselines

`RAND`, `ORACLE`, `CORR+CAL` (strong baseline from sister repo Exp 59, where Pearson-select plus recalibration beat proper-score selection in 20/20 cells).

## Models and harnesses

No new judge calls. The judge LLMs are those of Exps 10/11/14/15 (named above with harness). Analysis: Python 3 + numpy (`scripts/analysis.py`, tests in `tests/test_exp17.py`) on the Grok Bot box (CPU). Design QA before this commit (reviewers only, never judges): `agy` `gemini-4-carbon-high` (GO-WITH-CHANGES, 9 changes) and Cursor `agent` CLI (default model, reported as Grok 4.7; GO-WITH-CHANGES, 8 changes). Consensus applied: H1-only primary pool with `ENTAIL_MED3` as a labeled secondary; raw Spearman; corrected recalibration text; leave-kind-out transfer as the confirmatory endpoint (same-kind regret demoted to a transfer check); strict-inversion loss beside uniform tie-break; missing-data, ladder and empty-kind rules; leakage-free `V_rep`; task-cluster bootstrap with 50 inner splits per draw; symmetric veto; prior-exposure disclosure. Where the two disagreed (Cursor: surface-only audit -> semantic decision as confirmatory, no `V_rep`; agy: leave-one-semantic-kind-out as confirmatory, surface-only as a negative control), I took agy's leave-kind-out pair as confirmatory, Cursor's no-`V_rep` audit as its primary form, and kept both other contrasts as secondary.

## Cost estimate

`$0` (CPU reanalysis of committed files). No SNAP GPU, no API.

## Amendment 1 (2026-12-13, after the first run; metadata only)

The `ce_fit_slope_positive` sanity flag compared calibrated and raw Spearman at tolerance `1e-9`, but the committed calibrated Spearman for Exps 10/11 is rounded to 6 decimals, so the flag was spuriously `False` for those four configs. The tolerance is now `1e-5`. No loss, pick, interval or verdict depends on this flag (verified by diffing `results/summary.json` before and after). Raised by the agy results QA.
