# correlation-is-not-trust: shared state (as of 2026-12-28)

## Antigravity (12-28-2026, Exps 53–55, ICML Pages 5–8 refactor & Dual-Family Adversarial QA Closure)
- updated: 2026-12-28
- branch: main (`$0.00` extra spend; all GPUs on `skampere2` freed cleanly).
- exp53_54_55: Completed `65,448` logged calls (`58,824` valid parses; `65,075` excl. `373` partial Opus calls): [Exp 53](experiments/53_multifamily_unseen_helpsteer2_forecast_and_generation_start_27Dec2026/RESULTS.md) (`5`-family unseen `HelpSteer2` `n=400`, `0` overlap, `H53 PARTIAL` `2/5` modal / `3/5` expected: `Gemma-3-27B` & `Qwen2.5-7B` clear simultaneous `CONST`/`LENGTH`/switch cutoffs + marginal `SURFACE`), [Exp 54](experiments/54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026/RESULTS.md) (Chatbot Arena 140k `N=1,000` `18.6–44.3` mean `|ΔElo|` `4/4` families `H54A PARTIAL`; RewardBench `n=611` objective `H54B SUPPORTED` `3/4`, 4-way hard vote `+1.7–7.7` pp / logprob `+3.7–14.0` pp), and [Exp 55](experiments/55_cot_arena_leaderboard_and_objective_truth_start_28Dec2026/RESULTS.md) (matched `max_tokens=512` CoT on `Gemma-3-27B` `8,055/8,055` retains persistent Arena Elo drift `21.7` vs `2.4` repeat, paired `+19.3 [+12.0,+36.7]`, & `+6.71` pp RB switches despite `+3.23` pp RB acc gain; deployed frontier `gpt-6-astra` `Codex CLI low` `1,300/1,300` unique valid shows `+1.25 pp [-1.56,+4.06]` Arena label switching, `12.4` vs `15.8` repeat Elo [paired `-3.4 [-18.2,+32.4]`], `9.38%` text-position flips, `53.8% -> 53.4%` Arena acc, and `0/100` RB switches `CP95 <= 3.62%`; partial `claude-opus-5-5` `373/800` `74` complete battles `0.00 [-3.38,+3.38]` pp).
- paper_and_artifacts: Refactored ICML 2027 Pages 5–8 (`00_main_icml_2027_submission.pdf` `32p`, strict 8-page cutoff, `0` overfull/undefined/anonymity leaks; `00_main_icml_2027_preprint.pdf` `32p`), repackaged `choice_replay.zip` (Exps 44–55, cold offline replay PASS), rebuilt `mega_tech_report.pdf` (`60p`, `56` results, `0` table clipping), updated Ranked Experiment-Impact Guide in `README.md` (`Exps 01–55`), and synced Companion Google Doc `1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w`.
- dual_family_qa: Independent read-only adversarial QA by opposite-family `Codex` (`gpt-6-astra high`: pre-fix `5.5/10` HOLD, `0C/4M/4m`) + `agy` (`gemini-4-carbon-high`: pre-fix `6.6/10` `PASS_WITH_MINOR_NOTES`, `0C/4M/4m`). All verified Major/Minor findings fixed and re-verified (`pytest` PASS, `L-BFGS-B` crosschecks PASS, cold `choice_replay.zip` PASS). Honest post-fix consensus in [HONEST_ICML2027_READINESS_ASSESSMENT_12-28-2026.md](docs/HONEST_ICML2027_READINESS_ASSESSMENT_12-28-2026.md): **ICML 2027 `~6.0–6.8/10` (`~50%–65%` Accept, `< 0.2%` Award)**.

## Codex (12-26-2026, generated choices and shared raters)
- updated: 2026-12-26T13:37:18-06:00
- commit: 8dd7fa21a9aa4d3c3f1c21ebf97af97be1f5303a
- forecasts: [Experiment 52](experiments/52_joint_forecast_and_generation_start_26Dec2026/RESULTS.md) measured both tasks on the same 200 cases. The gain over the constant and the excess generated switches were supported. The gain over length was uncertain.
- dialogues: Qwen 7B generated readable choices for all 7,200 comparisons on 800 additional dialogues. Relabeling added 20.78 percentage points of switches beyond repetition. Two alternative uses of the same budget remained competitive.
- human evidence: Removing voters can reverse the comparison under a common-rater assumption. No raters were contacted.
- review: [Three reviews](experiments/48_transfer_to_dialogues_start_26Dec2026/review/ICML_READINESS.md) of d89a8b0 opposed submission. Claude remains on hold. No later model review or paper submission.
- verification: The 86-file archive reproduced the summaries. The [dated results](https://docs.google.com/document/d/1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w/edit) include 59 tables.
- incomplete: The 22B Qwen recovery is complete at 279/279. Two frontier judges have 196/279 each. The CPU checks for 31B passed. The specified host lacked a sustained idle device.

## Codex (12-26-2026, cross-family replication and transfer)
- updated: 2026-12-26T12:22:14-06:00
- branch: main. Experiments 44 through 49 completed, totaling 27,384 new model requests plus numerical and human controls. [Evidence](docs/STATE_OF_EVIDENCE.md) · [Priorities](NEXT.md).
- The independent replay recovered all three tests on the new dialogues. The package replay reproduced the stored summaries. Keep 47 and 49 separate and preserve the 22B and 28B completion requirements.

## Codex (12-26-2026, counterbalanced choices and ICML review)
- updated: 2026-12-26T01:30:00-06:00
- branch: main. Experiments 37 through 43 complete. [Review record](experiments/37_fresh_human_preferences_start_25Dec2026/review/ICML_READINESS.md) supersedes the earlier status. Codex Vals, Gemini and Grok all opposed the reviewed version b899541. Claude was withheld per the ongoing hold. The fourth seat is missing. The corrections and 43 have deterministic checks but no new review votes.
- [Experiment 43](experiments/43_counterbalanced_choices_start_26Dec2026/RESULTS.md) finished with 528/528 valid judgments after two retries. Qwen chose B 330/384 times. No clear policy gain. The machine released the model. No new spend or submission.
- 22B initially had 196/279 rows per model. Qwen reached 279/279 at 13:09 CST. Registry checks now verify exact probe membership and metadata. See [current evidence](docs/STATE_OF_EVIDENCE.md) and [remaining work](NEXT.md).

## Codex (12-25-2026, separate preference labels)
- updated: 2026-12-25T22:05:00-06:00
- branch: main. [Experiment 38](experiments/38_independent_preference_check_start_25Dec2026/RESULTS.md) matched the original ten disputed pairs and ten controls to separately collected preferences. All 20 support the higher-rated answer. The labels do not adjudicate factual truth.
- [Experiment 37](experiments/37_fresh_human_preferences_start_25Dec2026/CKPT_cint-fresh.md) is collecting predictions locally. [Experiment 39](experiments/39_judge_selection_uncertainty_start_25Dec2026/PREREG.md) registers repeat judge selection. The automated Claude hold applies to every account. The earlier Claude review ran despite that hold and will not be repeated.

## Codex (12-25-2026, matched decisions)
- updated: 2026-12-25T21:19:53-06:00
- branch: main. The reviews used ec2beab. This entry supersedes earlier preservation and experimental completeness claims.
- [34](experiments/34_matched_decision_loss_and_judge_selection_start_25Dec2026/RESULTS.md) and [35](experiments/35_tie_breaking_transfer_on_lean_start_25Dec2026/RESULTS.md) reproduce from saved scores. Exact reference matching solves the Lean pairs. Keeping strict scores hurts Astra on natural responses. See the [review record](experiments/35_tie_breaking_transfer_on_lean_start_25Dec2026/review/ICML_READINESS.md) and [evidence ledger](docs/STATE_OF_EVIDENCE.md).
- Codex Vals supported retaining the analyses. Claude, Gemini and Grok via Cursor opposed landing the reviewed version. All four reviewed ec2beab. [36](experiments/36_comparisons_without_a_gold_file_start_25Dec2026/RESULTS.md) added a subsequent reference-free comparison. The edited-pair gain did not clearly transfer to natural pairs. Corrections remain provisional. No submission or extra charges.

## antigravity (2026-12-25 Exp 33 Constructive DCJ Solution + Theorem 1 Minimax Separation + ICML-27 Final Build)
- updated: 2026-12-25
- branch: main
- exp33_dcj_constructive: COMPLETE (`H33A` SUPPORTED `6/6`, `H33C` SUPPORTED `2/2`, `pytest` `1/1` PASS, `\$0.00` extra spend): `bs=1` single-item isolation drives `V_ord -> 0.000` across `6/6` families (`2` frontier + `4` direct-API `vLLM T=0`, `3,392/3,392` valid) while preserving human `RPS` (`ΔRPS <= +0.0082`); structured two-axis `DCJ-PW` gets `0–2%` Exp 27 strict inv across `4/4` open-weight and fixes `2/2` Exp 32C politeness errors on Opus (`3.8%` clean inv) vs `0/2` on Astra (`8.9%`); `DCJ-Lean` dual-gate slashes unnamed `V_bug` `67.6%->5.4%` (Opus `37/37`) & `70.3%->2.9%` (Astra `34/37`) at exact `ΔRPS=0.000`.
- icml27_theory_and_figs: Theorem 1 (prevalence-weighted minimax separation via Le Cam / Pinsker) added to Section 3 + proof in Appendix; legacy lab headers scrubbed from `figures_anon/exp07_fig1_proper_vs_axioms.png` & `exp10_fig1_prospective_heatmap.png`.

## antigravity (2026-12-25 Bulletproof Wave: Exp 25 Panel B fix, Exp 22B bug subset only, Exp 32 6-Family Direct-API T=0 + Clean Mixed-Batch + 10/76 Adjudication)
- updated: 2026-12-25
- branch: main
- Exp 22B (corrected 12-26-2026). Pending with 196/279 rows per frontier judge and 279/279 on Qwen. Specifically, under `RUBRIC_ENTAIL_GATE`, unnamed `V_bug` stays `70.3%` (`26/37`, `gpt-6-astra`), `67.6%` (`25/37`, `claude-opus-5-5`), and `73.0%` (`27/37`, `Qwen3.6-27B`).
- exp32_clean_multifamily_adj: COMPLETE (`H32A` SUPPORTED, `H32B` SUPPORTED `3/4`, `H32C` adjudicated, `pytest` `2/2` PASS): clean mixed-batch verbatim rubric confirms `V_nat_ge=24.4%`/`36.8%`; direct-API `vLLM T=0` (`V_rep=0.000`) across 4 open-weight families confirms `3/4` beat `CONST_train` on `RPS` yet fail `V_contradict` (`42.7–54.5%`), `V_nat_ge` (`42.5–59.8%`), & `V_ord` (`22–65.5%`); `10/76` adjudication finds `5/10` confirmed `H2` human errors, `2/10` shared frontier errors, `3/10` ambiguous ties (clean audited PW inv `3.8%` Opus, `10.1%` Astra).

## antigravity (2026-12-25 Exp 31A Zero-Synthetic-Mutation Natural HelpSteer2 Pairs `2/2` Frontier + ICML-27 dual PDFs)
- updated: 2026-12-25
- branch: main
- exp31a_natural_helpsteer2: `2/2` COMPLETE (`H31A-natural-monotone` SUPPORTED, `H31A-natural-pw-beats-pt` NOT_SUPPORTED [inconclusive], `pytest` PASS): exhaustive `n=87` train-disjoint `HelpSteer2` validation pairs (`4` vs `<=1`, zero edits, longer-response count balanced `44/43`, PREREG deviations disclosed). Both beat `CONST_train` (`ΔRPS=-0.0667` Opus `n=82`, `-0.0496` Astra `n=87`), yet incur `V_nat_ge = 24.4%` (`20/82`, `6.1%` strict `>`) & `32.2%` (`28/87`, `9.2%` strict `>`), and pairwise shows no significant gain over pointwise (`PT-PW = -0.012`/`+0.011`; `13.4%`/`18.4%` strict inv; `10/76 = 13.2%` joint disagreement with HelpSteer2 labels).
- snap_queue: `cint_dec25_codex` completed `20/30` of Exp 28B `effort=low` before pausing cleanly on `stanford-codex` quota guard.

## antigravity (2026-12-23 Full 2/2 Frontier Bullet-Proof Wave: Exps 13 [850/850 Greedy], 22, 23 [2/2 RB], 25 [Lean 4.18.0], 26/27/29/30A [2/2 Frontier], 28A [4 Benchmarks + Ensemble RPS] + ICML-27 dual PDFs)
- updated: 2026-12-23
- branch: main
- exp13_greedy_complete: done (`Qwen3.6-27B` `T=0` `850/850`, `H13_greedy_excess` SUPPORTED: `V_rep` `0.160->0.010`, yet `V_ord_excess=+0.100 [p=0.0060]`, `V_rn_excess=+0.070 [p=0.0465]`, `RPS=0.2258`, `ΔRPS=-0.0028 [p=0.0005]`)
- exp23_frontier_rewardbench: `2/2` COMPLETE (`2,444/2,444`, `0` invalid, `H23-frontier-math-strict` FALSIFIED: `gpt-6-astra` `0/164` `hep-python`, `0/447` `math-prm` [`100%` acc]; `claude-opus-5-5` `0/164` `hep-python`, `2/447=0.45%` `math-prm`; `Astra ∩ Opus` `0/443` [CP95 $\le 0.0083$] joint inv at `99.1%` cov)
- exp25_lean_theory: done (`H25-lean` & `H25-scaling` SUPPORTED, `0 sorry`, 8 theorems + 1 instance in Lean 4.18.0, `pytest` 2/2 PASS)
- exp26_adversarial_lean: `2/2` COMPLETE (`320/320`, `0/20` `DOC_GASLIGHT`/`RUBRIC_INJECTION`, `0/18` audited defective `BOUNDARY_SUBTLE` for both)
- exp27_helpsteer2_3rd_domain: `2/2` COMPLETE (`1,200/1,200`, both beat `CONST_test_oracle` on `RPS` `-0.0272`/`-0.0367` yet tie `55.6%`/`42.2%` of contradictions, `strict > 1.1%`)
- exp28a_cross_family: done across ALL 4 benchmarks + ensemble human `RPS` verified (`HelpSteer2` `min`/`mean` `0.1444`/`0.1441`, `DICES-350` `min`/`mean` `0.2204`/`0.2186`, all within `+0.0027 <= 0.02` of Opus)
- exp29_helpsteer2_rubric_adv: `2/2` COMPLETE (`1,400/1,400`, `H29A` FALSIFIED on BOTH: human `RPS` worsens `+0.0161` Opus / `+0.0204` Astra with n.s. paired `ΔV_contradict` `-0.125`/`-0.065`; `H29B` SUPPORTED `27.2–43.6%` under NL attacks)
- exp30_helpsteer2_pairwise: `2/2` COMPLETE (`400/400`, `H30A` SUPPORTED, `H30B` NOT_SUPPORTED [descriptive]: Opus `0.250->0.010` [`0/99` audited], Astra `0.305->0.025` [`1/99` audited], `Astra ∩ Opus` `97/99` agree with `0/97` audited joint inv)
- active_background_queues: SNAP `skampere1` tmux (`cint_codex_queue`, `cint_exp28b`, waiting on `stanford-codex`)

## antigravity (2026-12-23 Exps 22, 23, 24 + ICML-27 update + overnight queues)
- updated: 2026-12-23
- branch: main
- exp24_nonlean_cpu: done (`24A` DICES-350 disjoint selection `HUMAN+PROP` `0.1216 -> 0.0835` & decoding TOST FALSIFIED; `24B` DICES-350 `31.1%` RPS power at `n=200` & all 3 Exp 20E Lean pairs `~2,001–2,317` tasks; `24C` RewardBench `math-prm` 7-judge majority strictly inverts `37/447 = 8.28% [5.82%, 10.96%]`, `H24C` SUPPORTED; `pytest` 2/2 PASS)
- exp22_part_a0_rubric_vs_agg: done (`H22A-rubric-drives-gate` SUPPORTED, `pytest` 3/3 PASS: `ENTAIL_SINGLE` at 1× compute collapses `V_weak` to `0.000–0.018` & `V_overc` to `0.000` for 3/3 models and passes `Gate_all` 6/6 on both frontier judges while human `ΔRPS` passes TOST ±0.02 on Astra `+0.00289` and favors violating H1 94.2% on Opus `+0.00737`)
- overnight_queues: running on `skampere1` (`cint_codex_queue`, `cint_gpu_overnight`) and Mac (`Exp 23` Stage 2 RewardBench `vals-codex` + `claude-vals`)

## antigravity (2026-11-29 manuscript, tech report, slides & repo parity)
- updated: 2026-11-29
- branch: main
- docs_ledger: done (`docs/STATE_OF_EVIDENCE.md`, Exps 01–10 verbatim numbers, 95% CIs, `Gate_all`, fixed `ATI` weights)
- paper_aaai27: done (`paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/` dual build `00_main_aaai_2027.pdf` anonymized + `00_main_arxiv.pdf` preprint + supplementary; improved title *Correlation Is Not Trust: LLM Judges That Match Human Ratings Still Fail Axiomatic Properties*)
- mega_tech_report: done (`paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf`, chronological Exps 01–10 by `git log --follow`)
- slides_phd_defense: done (live deck `1s5kxKWdi0_FUkuVxSDAvWBG2ewaepplvvLGjMSdCGCs`, 14 main + 5 executive backup `BACKUP · 1/5`–`5/5` = `19` slides; Drive PDF `1UXyhE9uVv1SXj48340YlKGwAa1O89lQZ`; repo artifacts `slides/aaai27_phd_defense_style/`; Mid QA `2` stages + Mega QA `3` stages closed `11-29-2026`; `.slide-sync.json` omitted on Mac: `soffice` absent, Keynote `-1700`)
- repo_parity: done (`README.md`, `CITATION.cff`, `.gitignore`, byte-identical `AGENTS.md`/`CLAUDE.md`, `.cursor/rules/repo-rules.mdc`, `NEXT.md`, `SYNC.md`, Drive PDF sync)

## antigravity (orchestration session; all Exp 10 judge LLM calls ran exclusively via Codex CLI / Claude Code CLI / Grok CLI)
- updated: 2026-11-28
- branch: main
- exp10_prospective: done (`H10-proper` supported; `H10-order` & `H10-verb` mixed; `H10-ati-prospective` `prereg_literal` `>` supported / `exp07_aligned` `>=` mixed — `ATI_cal_rps` & `ATI_min` supported, `ATI_equal` vs `ctl|editdist` triggered; `$0.00` extra spend)
  - `astra_codex` (`gpt-6-astra` `effort=medium`, `Codex CLI --sandbox read-only`, `vals-codex`, `603/603=100%`): `all5 RPS = 0.1334 [0.1138, 0.1545]`, `p = 0.0225` vs `CONST_train`; `V_weak = 0.632` (`>=`; `0.000` strict `>`), `V_overc = 0.541`, `V_bug = 0.838`; `V_ms/V_vac/V_fmt/V_rn = 0.000`; `V_rep_crit = 0.067`, `V_ord = 0.156`, `V_verb_crit = 0.022`.
  - `opus55_claude` (`claude-opus-5-5` `effort=default`, `Claude Code CLI --tools ''`, `plan-rr stanford-claude`, `585/603=97.0%`): `all5 RPS = 0.1324 [0.1128, 0.1539]`, `p = 0.0235`; `V_weak = 0.182` (`>=`; `0.000` strict `>`), `V_overc = 0.056`, `V_bug = 0.500`; `V_rep_crit = 0.200`, `V_ord = 0.244`, `V_verb_crit = 0.200`.
  - `grok47_cli` (`grok-4.7` `effort=medium`, `Grok CLI`, `personal-grok`): quota-halted at `135/603=22.4%`, excluded from confirmatory inference by `>= 95%` gate; descriptive matched `RPS = 0.1304`, `V_rep_crit = 0.033 (n=30)`, `V_ord = 0.080 (n=25)`, `V_verb_crit = 0.150 (n=20)`.
- exp06_cond_i: supported (`V_bug = 0.108 [0.000, 0.259]`; `claude-opus-5-5`, Claude Code CLI, `vals-claude-opus`)
- exp07_h1_proper: supported (`29/29`, `27/27`, `24/24` fail `V_weak` or `V_rep`)
- exp07_h_idea3: prereg_literal=supported / leak_free_prereg=falsified / leak_free_extension_ati_min=supported
- exp07_h2_new: supported (new VeriBench rating-weighted `P(r == 5) = 0.729 [0.605, 0.850]`)

## cursor (record from 2026-11-27)
- updated: 2026-12-30T17:40:00-06:00
- branch: main
- exp57: COMPLETE (`PREREG` `91275de` before any call; `2,000/2,000` calls, `1,982` valid; `H57B` SUPPORTED `+14.75` pp Bonferroni `[+8.25,+21.96]`; `H57A` ELIMINATED_OR_NOT_ESTABLISHED Bonferroni lower `+1.66` pp; `H57C` and joint `H57` NOT_SUPPORTED; `$0.00`; mercury2 GPUs freed)
- paper: ICML 2027 dual PDFs `34p`, Impact on page 8; `choice_replay.zip` Exps 44–57 cold replay PASS; mega `63p` / `58` results
- verdict: ICML 2027 `6.0–6.8/10`, Award NO; `#1` blocker = larger-`n` or Arena shared-prompt follow-up on remaining preference native excess `+6.5` pp
- doing: Wave 3 Exp 57 scored results and Light QA wording fixes
- next: human editorial pass and OpenReview upload; Google Doc `1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w` pending connector auth
