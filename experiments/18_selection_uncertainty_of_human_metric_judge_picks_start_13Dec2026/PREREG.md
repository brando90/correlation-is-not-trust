# PREREG: 18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026 (date: 2026-12-13)

**Date:** 2026-12-13 (America/Los_Angeles). Committed before any run of `scripts/selection_uncertainty.py` on the private human ratings. Changes after the first run go in a dated "Amendment" section.
**Author / session:** Grok Bot (AGI executor, task CINT-4, overnight push) for Brando Miranda. CPU only on SNAP (skampere1), no model calls, $0.

## Why (one paragraph)

Exp 17 found that choosing a judge by human correlation (`CORR`) costs Lean-grounded eval decisions, that the proper-score pick (`RPS`) matches or beats a property audit (`PROP_x`), and that `CORR+CAL = CORR`. But Exp 17 held the `CORR` and `RPS` picks fixed at their full-sample values, and the `RPS` pick (`claude-opus-5-5`) beats `gpt-6-astra` by only 0.001 `RPS`. Both Exp 17 QA reviewers (agy, Cursor) said the main open attack is selection uncertainty: if the human-side data were resampled, how often would each human metric pick each judge, and what eval-decision loss would a practitioner who selects by that metric expect? This experiment answers that with the private per-item human ratings (never committed).

## Hypotheses

- `H18-corr-vs-rps` (primary): integrating human-side selection uncertainty, the judge picked by raw human Spearman has higher Lean-grounded best-of-n loss than the judge picked by held-out `CE_fit RPS`.
- `H18-human-vs-prop` (primary, two contrasts): the property-audit pick (`PROP_x`, leave-kind-out, no human data) has lower loss than (a) the `CORR` pick and (b) the `RPS` pick, under the same uncertainty.
- `H18-rps-fragile` (descriptive): in `POOLED_H1` no config is the `RPS` pick in at least 80% of human-side draws.
- `H18-indistinguishable` (descriptive): the paired 95% interval of `RPS(e15_astra_codex_k3) − RPS(e10_opus55_claude)` and of their raw-Spearman difference both include 0, while the paired interval of their `D1_weak_xfer` decision loss difference excludes 0.

## Data

- Private: `items.jsonl` of the VeriBench human study (sha256 `ad9ed552...a96c`, asserted), on skampere1 only, read in place. Fields used: `item`, `task`, `split` (train vs val/test), `all5_ratings`. Never copied into the repo; only aggregates are written.
- Public: the 17 complete `scores_*.csv` of Exps 10/11/14/15 (the Exp 17 pool), rows `CRIT_TR` (train) and `CRIT_HO` batch `CRIT_R1` (held-out), multi-rotation configs reduced by the per-item median; and the Exp 10 probe rows used by Exp 17 (decision side), loaded with Exp 17's own `load_panel`/`build`.
- Panels: `POOLED_H1` (primary, 14 configs), `P_10_11` and `P_15` (replication), `POOLED_ALL17` (secondary, labeled; `ENTAIL_MED3` caveat as in Exp 17).

## Parity gate (before any bootstrap)

Recompute, on the full sample, each config's raw Spearman (judge score vs mean of `all5` ratings on its scored `CRIT_R1` items) and held-out `CE_fit` `RPS`/`CE`/`TVD` (Exp 07 `fit_ce_ordinal` fit on its scored `CRIT_TR` items, Exp 07 `per_item_losses`). Each must match the committed value used by Exp 17 within `1e-4`. A `POOLED_H1` config that fails parity aborts the primary analysis (reported, not patched); a failure elsewhere is reported, labeled. One allowed fix, decided now: if a failure is explained by a definable data-reduction difference from the committed analysis (for example mean vs median over repeated judge calls, or a different train/held-out item filter), the reduction is switched to the committed analysis's one, documented in a dated Amendment, and parity is re-checked, all before any bootstrap draw is run. The script also has a parity-only mode (`EXP18_PARITY_ONLY=1`) that computes no bootstrap.

## Procedure

- `B = 2000` draws, seed `20261128`. Each draw does three independent task-cluster resamples with replacement: (1) human-study train tasks (refit every config's `CE_fit` map), (2) human-study held-out tasks (recompute every config's raw Spearman, `RPS`, `CE`, `TVD` with items weighted by task multiplicity), (3) Lean decision tasks of the panel (Exp 17 `build` per-task losses, weighted by multiplicity). The same indices are used for all configs (paired).
- Picks per draw: `CORR` = max raw Spearman; `RPS`, `CE`, `TVD` = min; `CORR+CAL` = `CORR` (Exp 17); `PROP_x` = Exp 17's `prop_pick` with the decision's leave-kind-out keys (`PROP_no_weak` for `D1_weak_xfer`, `PROP_no_overc` for `D1_overc_xfer`, `PROP` for the rest) computed on the resampled decision tasks (in-sample on tasks, but it never sees the decision's defect kind and uses no human data). Ties within a rule: average over tied configs.
- Loss of a rule in a draw = the picked config's multiplicity-weighted mean loss on the resampled decision tasks. Decisions: `D1_weak_xfer`, `D1_overc_xfer` (confirmatory), `D1`, `D2`, `D3_weak`, strict `D1s` (secondary). Uniform tie-break as in Exp 17.
- Report per panel and decision: pick probabilities per rule, mean loss per rule with 95% percentile interval, and contrasts `CORR − RPS`, `CORR − PROP_x`, `RPS − PROP_x` (point = mean over draws, 95% percentile interval, tail `p = (1 + #{Δ_b ≤ 0}) / (B + 1)`). Also the full-sample (no resampling) values for reference.
- Secondary (labeled): the same with rater resampling added (each item's 5 `all5` ratings resampled with replacement within the item, every draw).

## What decides it (stated before the run)

"Wins" = 95% interval lower bound > 1e-12; "loses" = upper bound < -1e-12. Confirmatory decisions: `D1_weak_xfer` and `D1_overc_xfer` in `POOLED_H1`; replication panels `P_10_11`, `P_15` veto CONFIRMED on a loss.
- `H18-corr-vs-rps` (`Δ = CORR − RPS`): CONFIRMED if wins on both and no replication loss; PARTIAL if wins on exactly one and loses on neither; REFUTED if it loses on either in `POOLED_H1`; else INCONCLUSIVE.
- `H18-human-vs-prop`: the same rule, separately for `CORR − PROP_x` and `RPS − PROP_x`.
- `H18-rps-fragile`: SUPPORTED if the modal `RPS` pick in `POOLED_H1` has probability < 0.80, else NOT SUPPORTED.
- `H18-indistinguishable`: SUPPORTED if both human-metric paired intervals include 0 and the decision-loss paired interval excludes 0; otherwise NOT SUPPORTED (which part failed is reported).

## Baselines

`RAND` (mean loss of all configs), `ORACLE` (min loss in the draw), the Exp 17 fixed-pick values.

## Prior exposure

The analyst has seen Exp 17's results (fixed-pick regrets, all public in this repo, and the 0.001 `RPS` gap). No human-side resampling has been computed by anyone. No threshold here is tuned on Exp 17's numbers beyond the 0.80 fragility cutoff, chosen as a round number.

## Models and harnesses

No new judge calls. Judge LLMs as in Exps 10/11/14/15 (listed in Exp 17 RESULTS.md). Analysis: Python 3 + numpy + scipy on skampere1 CPU, reusing Exp 07 and Exp 17 functions by import. QA: agy (Gemini) and Cursor agent CLI reviewers only.

## Cost

$0 (CPU). No GPU, no API.

## Amendment 1 (2026-12-13, before any bootstrap draw; commit 4d7b09e)

The parity-only pass showed that `items.jsonl` stores ratings as `p1..p5`, not `all5_ratings`. `load_items` now applies Exp 07's `p1..p5 -> all5_ratings` reduction. After this, full-sample parity is exact (|diff| < 5e-7) for all 17 configs.

## Amendment 2 (2026-12-14, after the first full run; raised by agy results QA)

1. Bug fix in the secondary rater-resampling branch: the first run drew rater resamples from one RNG stream config by config, so configs did not share the same per-item resample (not paired, against this PREREG). Now one per-item resample is drawn per bootstrap draw and shared by all configs and all copies of an item. Both variants were rerun; the primary branch has no rater resampling and its draws are unchanged.
2. `verdict()` used "at least one win" for PARTIAL; the PREREG says exactly one. Fixed (it changes no verdict in this run, because no primary win occurred).
3. Wording: `PROP_x` is leave-kind-out only for the confirmatory `D1_weak_xfer`/`D1_overc_xfer`; the secondary `D1`, `D2`, `D3_weak` use the full six-property `PROP` (in-sample on tasks and kinds), as in Exp 17.
4. Git provenance: commits 3170d9f, 4d7b09e, 5300b93, 65d49c8 and e7d5454 were pushed from Brando Miranda's SNAP account, whose global git identity is a placeholder ("YourName"). History is not rewritten; later commits use a repo-local identity.
