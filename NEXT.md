# Next (as of 2026-11-28)

## Completed on 2026-11-28

1. **Exp 10 (`experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/`) — `H10-proper` `supported`; `H10-order` & `H10-verb` `mixed`; `H10-ati-prospective` `prereg_literal` (`>`) `supported` / `exp07_aligned` (`>=`) `mixed` (`ATI_cal_rps` & `ATI_min` `supported`; `ATI_equal` vs `ctl|editdist` triggered `falsified`). `$0.00` extra spend.**
   - Prospective zero-exposure `0–5` `H1` judging across two complete (`>= 95%`) frontier labs plus one quota-halted partial slice:
     - `gpt-6-astra` (`medium` effort, `Codex CLI --sandbox read-only`, `vals-codex`, `603/603 = 100.0%`): held-out `all5 CE_fit RPS = 0.1334 [0.1138, 0.1545]` (`p = 0.0225` vs. `CONST_train`), `ICC(A,1) = 0.7855`, `V_ms/V_vac/V_fmt/V_rn = 0.000`, `V_rep_crit = 0.067`, `V_ord = 0.156`, `V_verb_crit = 0.022`, **but fails `V_weak = 0.632 [0.439, 0.807]` (`>=`; `0.000` strict `>`), `V_overc = 0.541 [0.378, 0.703]`, `V_bug = 0.838 [0.588, 1.000]`**.
     - `claude-opus-5-5` (`default` effort, `Claude Code CLI --tools ''`, `plan-rr stanford-claude`, `585/603 = 97.0%`): held-out `all5 CE_fit RPS = 0.1324 [0.1128, 0.1539]` (`p = 0.0235`), `ICC(A,1) = 0.8119`, sharp semantics (`V_weak = 0.182` under `>=`, `0.000` strict `>`; `V_overc = 0.056`; `V_bug = 0.500`), **but fails `V_rep_crit = 0.200 [0.111, 0.311]`, `V_ord = 0.244 [0.111, 0.400]`, `V_verb_crit = 0.200 [0.111, 0.311]`**.
     - Fixed Exp 07 `ATI` (not refit): under literal `PREREG.md:97` (`>`), `H10-ati-prospective = SUPPORTED` (`MAE = 0.0100`, `claude-opus-5-5` passes `Gate_all`, `ATI_equal = 0.8988 / 0.9574 > 0.8333`); under Exp 03/07 `>=`, `H10-ati-prospective_exp07_aligned = MIXED` (`ATI_cal_rps` `MAE = 0.0067` & `ATI_min = 0.368, 0.800 > 0.000` `SUPPORTED`, `0/2` pass `Gate_all`, `gpt-6-astra` `ATI_equal = 0.7935 < ctl|editdist 0.8333` triggers falsification).
     - `grok-4.7` (`medium` effort, `Grok CLI`, `personal-grok`) halted at `135/603` (`22.4%`) on free Grok Build quota and was excluded from primary confirmatory inference by the pre-committed `>= 95%` completeness gate (descriptive matched `RPS = 0.1304`, `V_rep_crit = 0.033`, `V_ord = 0.080`, `V_verb_crit = 0.150`).

## Completed on 2026-11-27

1. **Exp 08 (`experiments/08_task_heldout_calibration_of_exp05_judges/`) — `H1-cal` untestable. `$0.00` CPU.**
   - Leave-one-task-out ordinal calibration of the three experiment 05 score files, with the constant fit only on the training tasks. No configuration beats that constant on `RPS` (A `+0.0007 [-0.0046, +0.0060]`, A2 `+0.0020 [+0.0008, +0.0035]`, B `-0.0066 [-0.0229, +0.0136]`). The raw point-mass gap stays `+0.20` to `+0.31`, so the experiment 05 result was not an artifact of an in-sample constant.
   - Where the slope is positive on all 25 tasks (A and B), exact `V_bug` is unchanged. B's declaration-rename share above `0.05` falls from `0.375 [0.167, 0.542]` to `0.000`, while the exact-change share stays `0.583`. A2 has a negative slope on `5/25` tasks and is reliably worse than the constant on `RPS`, `TVD`, and `CE`.

2. **Exp 09 (`experiments/09_selection_gap_human_correlation_vs_formal_properties/`) — `H-gap` mixed, `H-gap-fitted` falsified, `H-pred` supported. `$0.00` CPU.**
   - On the 56 experiment 03 configurations, grouped so a `terminus2` judge agent stays with its base judge LLM, the highest-`rho_heldout` config and the highest-`ATI_equal` config differ in `3/6` families. Mean Spearman regret `0.158`. Mean extra gate failures `0.167` (the pre-registered support cut was `0.5`). Both picks fail `V_weak` or `V_rep` in `6/6` families.
   - A ridge whose target is `rho_heldout` has failure gap `0` (falsified) and out-of-fold Spearman `0.424 [0.195, 0.607]` (`p = 0.0018`). Experiment 07 already reported the unfitted `ATI_equal` Spearman `0.788` with the same human correlation.

## Completed on 2026-11-26

1. **Exp 06 Arm I — `supported`.** Implementation-equivalence rubric, judge LLM `claude-opus-5-5`, Claude Code CLI, `vals-claude-opus`, `$0.00` extra. `V_bug` `0.108 [0.000, 0.259]`.
2. **Exp 07 — `$0.00` CPU.** `H1-proper` supported (`29/29` `CONST_train`-beating configs still fail `V_weak` or `V_rep`). `H-Idea3` literal supported / leak-free preregistered falsified / `ATI_min` extension supported. `H2-new` supported (New VeriBench rating-weighted `P(r == 5) = 0.729 [0.605, 0.850]`; non-ceiling disagreement `0.886 [0.773, 0.977]`).

## Remaining open items (do not fabricate)

1. **Full third-lab completion for `grok-4.7` / `gemini` prospective panel (optional follow-up).** Exp 10 preserved `27/121` `grok-4.7` (`personal-grok`) batches before free quota exhaustion; finishing the remaining `94` batches (`79` property-probe + `15` criterion/factorial batches) requires quota reset or a clean fresh plan lane without `agy`/Llama 4/extra spend.
2. **New VeriBench human annotation.** Experiment 07's New VeriBench file is an interim multiset: `247` ratings, `100` items, `min_n = 2`, `max_n = 4`, no rater ids. Per-rater severity on that wave waits on the rest of the ratings. The raw TSVs stay off this public repository.
3. **Off-repo path for experiment 08 & 10 reruns.** The sha-pinned VeriBench experiment 100 `items.jsonl` (`ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c`) is not in this repository. `scripts/analysis.py` exits if the sha does not match.
