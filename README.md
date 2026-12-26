# Correlation Is Not Trust: LLM Judges That Match Human Ratings Still Fail Axiomatic Properties (as of 12-25-2026)

As of 12-25-2026, [Experiment 34](experiments/34_matched_decision_loss_and_judge_selection_start_25Dec2026/RESULTS.md) tests whether human agreement predicts decisions under the same loss, on the same prompts.

[Experiment 35](experiments/35_tie_breaking_transfer_on_lean_start_25Dec2026/RESULTS.md) tests whether resolving only ties improves decisions across six other judges.

**Main question being de-risked:** Do judge LLMs and judge agents that match or outperform human raters on proper scores (`RPS`, `CE`), the distribution distance `TVD`, or rank correlation still fail foundational axiomatic trust properties—and are human rater pools themselves consistent enough to serve as the sole validation target?

**TLDR (12-14-2026, honest framing):** Descriptive `H1` is **confirmed**: judges that match or beat human agreement still violate compiler-checked properties. All `22/22` high-correlation configs (`ρ ≥ 0.70`, `Exp 03`), all `29/29` calibrated `RPS`-beating configs (`Exp 07`), and all `3/3` zero-exposure judges that beat `CONST_train` (`gpt-6-astra` `ΔRPS -0.041 [-0.072, -0.013]`, `claude-opus-5-5` `-0.042 [-0.076, -0.011]`, `Qwen3.6-27B` `-0.028 [-0.061, -0.001]`; `Exps 10–11`) tie weakened/over-constrained statements with gold or flip under reordering. Whether choosing judges by human agreement **causes worse decisions** is **inconclusive**: with picks fixed, correlation costs `+0.27 [0.15, 0.38]` Lean best-of-n regret vs a property audit (`Exp 17`), but every selection contrast becomes inconclusive once pick uncertainty is resampled (`Exp 18`). What survives: **human metrics do not detect a difference between judges that Lean decisions separate** (top-two judges: paired bootstrap-mean `ΔRPS 0.008 [-0.009, 0.054]`, full-sample difference `0.001`; Lean loss difference `0.286 [0.167, 0.408]` (bootstrap mean; full-sample difference `0.285`); this is non-detection on 15 held-out human tasks, not equivalence). Under the 0..5 rubric, all harm from Exp 17's fixed best-of-n selections is ties with gold (0 strict inversions), and strict inversions are near zero under Exp 18 reselection, because gold sits at the ceiling. `H2` is narrowed to **between-rater** disagreement (Lean exact agreement `0.294 [0.237, 0.353]`); within-rater consistency is untested (no item was rated twice). `ATI` is exploratory only (it does not beat naive baselines prospectively, `Exp 12`). A ceiling-free forced-choice follow-up (`Exp 19`, strict-inversion loss, Lean + RewardBench math/code) is **complete (7/7 judges, 12-20-2026)**: Lean CORE strict inversions are 0–2.3% per judge and the six-judge panel mean is `0.0063 [0.0013, 0.0127]` (nonzero, below the 0.05 margin); `H19-strict` **not supported**; CORE order flips range from `0.015` (`Qwen3.6-27B`) to `0.477 [0.383, 0.568]` (`Qwen2.5-7B`); every judge strictly prefers wrong RewardBench math solutions on `0.038–0.152` of pairs (a post-hoc audit found 35/447 math-prm prompts corrupted by a prompt-builder bug; those 35 prompts were rerun for all 7 judges with the fixed builder; the math result is descriptive only); `Qwen3.6-27B`, the Exp 19 judge with the lowest human RPS (`0.1459`; the next lowest, Qwen3.5-9B, is `0.1721`), has 0/132 CORE inversions and `0.015` flips; `H19-sep` **not supported** on the preregistered pair `Qwen3.6-27B` vs `Qwen3.5-9B` (full-sample human `ΔRPS 0.026`, bootstrap mean `0.023`, 90% `[-0.003, 0.053]`, equivalence within ±0.02 not established; Lean CORE Δacc `-0.155 [-0.184, -0.126]`; Spearman does separate them, full-sample `Δρ -0.459`, bootstrap mean `-0.437 [-0.738, -0.091]`); `H19-mislead` **not supported** (0/15). Exp 07 Part C post-hoc re-score on the 12-14-2026 snapshot (318 ratings): `P(r==5) = 0.726 [0.597, 0.839]`, `H2-new` unchanged. **Exp 20 (registered retrospective CPU stress tests, 12-20-2026, `d570a11` -> `269da40`):** (20A) fixed-weight rubric/aggregation change (`Exp 14`) passes human `ΔRPS` TOST ±0.02 on `gpt-6-astra` (`+0.0042 [-0.0077, +0.0181]`) and `Qwen3.6-27B` (`-0.0050 [-0.0163, +0.0049]`) and favors the violating rubric on `claude-opus-5-5` in 92.8% of resamples (`+0.0058 [-0.0007, +0.0240]`) while cutting `D1_weak_xfer` to `0.000` for all 3; (20B) `Qwen3.6-27B` two-order abstention gives `0.000` Lean CORE strict error at 98.5% coverage while pointwise 0–5 loss exceeds order-averaged pairwise loss for 5/6 judges; (20C) strictly task-disjoint `PROP_lko` (`R=200`) is null within `POOLED_H1` (`+0.018`) but cuts held-out weakening loss `0.272 -> 0.047` (`+0.225` [+0.075, +0.434], 2.5--97.5% range across the R=200 task splits, not a population CI) in `POOLED_ALL17`; (20D) Exp 03 family-clustered logit ($G=6$) shows 56/56 fail overall, `V_weak` drops with $\rho$ (`12/22` vs `29/34` at `>0.20`, $\hat\beta=-5.615$, $p=0.024$), the slope for thresholded `V_rep > 0.25` failure has a CI including 0 ($p=0.489$) while continuous `V_rep` declines with $\rho$ ($-0.236$ $[-0.425, -0.047]$), so `H20D` is partial; (20E) separating the executed top-2 `POOLED_H1` pair (`e10_opus55_claude` vs `e14_astra_codex_h1single`; the preregistration named `e14_opus55_claude_h1single` vs `e10_opus55_claude`) on human `ΔRPS=0.00094` at 80% power requires ~2,271 held-out human tasks by a fixed-calibration plug-in extrapolation, vs `n=8` Lean tasks.

**Quick Links:** [ICML-27 Anonymous Submission PDF](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_submission.pdf) · [ICML Preprint PDF (SDR/arXiv)](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_preprint.pdf) · [Mega Tech Report (12p)](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf) · [Live Google Slides (19p)](https://docs.google.com/presentation/d/1s5kxKWdi0_FUkuVxSDAvWBG2ewaepplvvLGjMSdCGCs/edit) · [Slides Drive PDF (19p)](https://drive.google.com/file/d/1UXyhE9uVv1SXj48340YlKGwAa1O89lQZ/view) · [Slides Repo Exports](slides/aaai27_phd_defense_style/) · [Evidence Ledger](docs/STATE_OF_EVIDENCE.md) · [Google Drive PDFs](https://drive.google.com/drive/folders/10IuFZUAcPmzNGjixCH0nomuxR6I9Hb2F)

**Sibling Repo Boundary (never mix experiments):**
- `brando90/correlation-is-not-trust` (this repo): axiomatic failures & human ceiling despite high human alignment.
- [`brando90/judges-dont-need-psychometrics-or-corr`](https://github.com/brando90/judges-dont-need-psychometrics-or-corr): `CE`/`RPS` vs. correlation as training/selection objective.
- [`brando90/judge-reference-anchoring`](https://github.com/brando90/judge-reference-anchoring): reference-anchoring bias against valid non-matching solutions.

---

## Summary of Preregistered Experiments (`Exps 01–19`)

Full numbers, 95% intervals, harnesses, models, and negative controls live in [`docs/STATE_OF_EVIDENCE.md`](docs/STATE_OF_EVIDENCE.md) and [`experiments/README.md`](experiments/README.md).

| Exp | Setting & Harness / Model Coverage | Headline Metric (`[95% CI]`; Exp 01: across-rater / split-half intervals) | Verdict |
|---|---|---|---|
| **01** | `DICES-350` (`350` items, `123` raters) | Pool split-half `r = 0.952` hides single rater `r = 0.479 [0.089, 0.671]`; binary agree `0.732 [0.355, 0.876]` | `H2` cross-rater **supported** |
| **02** | `Qwen2.5-Instruct` `1.5B–14B`, `MATH-500` | `Spearman(C, P2) = -0.98`, `Spearman(C, P1) = -0.93` (`n=8`; shares gold bit, no humans) | **Mixed / no claim** |
| **03** | `56` logged configs (`50` `vb103_judge` + `6` `terminus2`) + `4` controls; Lean 4 pool | `22/22` with `rho_heldout >= 0.70` fail axioms (`18/22` `V_rep`, `12/22` `V_weak`); human exact agree `0.294 [0.237, 0.353]` | `H1`, `H2` **supported** |
| **04** | VeriBench `FSC` (`M1`–`M6`; `claude-sonnet-4-6`, `gpt-5.4` low) + `claude-opus-5-5` gaming | `M1` `V_equiv = 0.750` / `0.615`; real swap `0.600` (`M1`), `0.500` (`M5`); `judge_only` `V_mono = 1.000` -> gated `0.000` | `H1-equiv`, `H1-game` **supported** |
| **05** | Pilot (`gpt-6-astra` `P4`/`P8`, `claude-opus-5-5` `P4`; `75` files + `123` probes) | Raw `RPS = 0.282–0.395` vs constant `0.077`; `V_bug = 0.568–0.757`; `B` Spearman `0.388` | Proper `H1` **untestable**; Spearman `H1` pilot |
| **06** | Mechanism (`Exps 03–05`) + Condition I (`claude-opus-5-5`, Claude Code CLI, `vals-claude-opus`, `RUBRIC_I`) | `partial(rho, V_weak \| V_bug) = -0.766`; **`RUBRIC_I` cuts `V_bug` `0.568 -> 0.108 [0.000, 0.259]`** (`RN_d > 0.05` `0.375 -> 0.083`) | CPU **mixed**; Cond. I **supported** |
| **07** | Train/Test ordinal calibration (`Exps 03`); `ATI`; Old vs. New VeriBench | **`29/29`** (`RPS`), **`27/27`** (`RPS+CE+TVD`), **`24/24`** (`<=` `LORO`) fail `V_weak`/`V_rep`; `ATI_min` (`4/4` controls rejected); New VB non-ceil disagree `0.886 [0.773, 0.977]` | `H1-proper`, `H2-new` **supported**; `ATI` literal / `ATI_min` **supported** |
| **08** | Leave-one-task-out (`24 -> 1`) ordinal calibration on `Exp 05` (`A`, `A2`, `B`) | `CAL - CONST` `RPS`: `+0.0007` (`A`), `+0.0020` (`A2`), `-0.0066` (`B`) | `H1-cal` **untestable** |
| **09** | Within-family selection gap (`56` `Exp 03` configs across `6` base-weight families) | `argmax rho` vs `argmax ATI_equal` differ in `3/6` (gap `0.167 < 0.50`); both fail in `6/6`; ridge fail gap `0.000` | `H-gap` **mixed**; `H-gap-fitted` **falsified**; `H-pred` **supported** |
| **10** | Prospective zero-exposure `0–5` audit (`513` probes, `603` judgments): `gpt-6-astra` (`Codex CLI`, `vals-codex`, `603/603`), `claude-opus-5-5` (`Claude Code CLI`, `stanford-claude`, `585/603`), `grok-4.7` (`22.4%` excluded) | Both complete labs beat `CONST_train` & match/beat `LORO` (`RPS = 0.1334`, `0.1324`), yet fail orthogonal axioms (`gpt-6-astra` `V_weak = 0.632`, `V_overc = 0.541`; `opus-5-5` `V_rep_crit = 0.200`, `V_ord = 0.244`, `V_verb_crit = 0.200`); fixed `ATI_cal_rps` `MAE = 0.0067` (`>=`) | `H10-proper` **supported**; `H10-order`/`verb` **mixed**; `H10-ati` `>` **supported** / `>=` **mixed** |
| **11** | Open-weight GPU panel on Exp 10 probes (`513` probes, `603` judgments; vLLM `v0.21.0`, `scripts/run_vllm_judges.py`, SNAP `skampere3` B200, greedy `temp=0.0`): `Qwen/Qwen3.6-27B` (`603/603`), `Qwen/Qwen3-Coder-30B-A3B-Instruct` (`603/603`), `microsoft/phi-4` (`20/603 = 3.3%` context-overflow excluded) | `Qwen/Qwen3.6-27B` beats `CONST_train` (`RPS = 0.1459 [0.1276, 0.1649]`, `Δ = -0.0280 [-0.0610, -0.0013]`, `p = 0.1039`, `CE = 1.609 [1.508, 1.714]`, `TVD = 0.447 [0.406, 0.487]`, `Spearman = 0.6776`) yet fails `V_overc = 0.378 [0.211, 0.568]`, `V_ord = 0.400 [0.244, 0.578]` (`p = 0.0010`), `V_verb_crit` excess `0.156` (`p = 0.0305`); `Qwen3-Coder-30B-A3B` fails `CONST_train` (`RPS = 0.1788`, `p = 0.4918`); fixed `ATI_cal_rps` `MAE = 0.0334` (`>=`) / `0.0235` (`>`) | `H11-proper`, `H11-order`, `H11-verb` **supported**; `H11-ati` `>=` **mixed** / `>` **supported** |
| **12** | `ATI` vs naive baselines, paired LORO audit (CPU) | `ATI_cal` beats naive constants on Exp 07 test but not on 4 prospective judges (paired CI includes 0); frontier judges beat human LORO on `RPS` | `H12-ati-vs-naive` **falsified**; `H12-loro-paired` **supported** |
| **13** | `DICES-350` non-Lean (`5/5` primary arms + greedy sensitivity, `4,700` clean judgments) | `4/5` beat `CONST_train` on `RPS` (`gpt-6-astra` `-0.0076`, `claude-opus-5-5` `-0.0108`, `Qwen3.6-27B` `-0.0023 [-0.0037, -0.0009]`, `Qwen3-Coder-30B-A3B` `-0.0015`); `Qwen3.6-27B` violates all 5 axioms (`0.160–0.290`, greedy `V_ord=0.110`); `gpt-6-astra` `V_ord - V_rep = +0.100 [+0.040, +0.170]` | `H13-proper-nonlean` **supported**, `order/verb/rn` **supported**, `mono-tail` **supported** (literal rule; excess over repeat noise n.s., `p >= 0.123`) |
| **14** | Graded weakening, `ENTAIL_MED3` rubric | 3 judges beat `CONST_train` and pass `Gate_all` 6/6 when the rubric names the perturbations (reachability, not detection) | **supported** (reachability) |
| **15** | Expanded prospective panel (`7/10` arms) | Only `gpt-6-astra` (`-0.0402 [-0.0706, -0.0141]`) and `Qwen3.6-27B` (`-0.0200 [-0.0409, -0.0041]`) beat `CONST_train`; all 7 exceed the violation threshold | **partial** |
| **16** | Pointer: CE vs correlation fit error vs N | CE-fit error ~a/N; raw correlation fit has no N-law | pointer (sibling repo) |
| **17** | Downstream-decision regret, fixed picks | `CORR - PROP_x` weak-transfer regret `0.268 [0.146, 0.384]`; RPS matches or beats the audit; `CORR+CAL = CORR`; all harm is ties | `H17-regret` **partial**; `H17-rps` **refuted** (superseded by 18) |
| **18** | Selection uncertainty of human-metric picks | All selection contrasts **inconclusive** (`CORR - RPS 0.110 [-0.260, 0.372]`); top-two judges not separated by human metrics (`ΔRPS` bootstrap mean `0.008 [-0.009, 0.054]`, full sample `0.001`) but Lean-separable (bootstrap-mean loss difference `0.286 [0.167, 0.408]`, full sample `0.285`) | `H18-indistinguishable`, `H18-rps-fragile` **supported** |
| **19** | Forced-choice pairwise, no ceiling (Lean 245 + RewardBench 611 pairs, 6 primary + 1 secondary open-weight judges) | strict-inversion loss preregistered | complete (7/7 judges): panel Lean CORE strict inversion `0.0063 [0.0013, 0.0127]`; `H19-strict`, `H19-sep`, `H19-mislead` **not supported**; panel nonzero below 0.05 margin |
| **20** | 5 registered retrospective Reviewer 2 CPU stress tests (20A–20E) | 20A TOST ±0.02 (2/3 pass, 3rd favors H1 92.8%); 20B `Qwen3.6` 0.000 err @ 98.5% cov, 5/6 PT>PW; 20C task-disjoint `+0.225` in `POOLED_ALL17`; 20D GLM partial; 20E `n~2,271` vs Lean `n=8` | **complete** (20A/20D partial; 20B/20E supported; 20C pool-dependent) |
| **21** | Prospective frozen selection on 20 one-line Lean 4.37.1 specs (`480/480`) | `0.000` weakening loss for all 4 configs; over-constraining loss `0.500` (`gpt-6-astra`) & `0.300 -> 0.200` (`claude-opus-5-5`) | **NOT SUPPORTED** (null boundary on one-line specs) |
| **22** | 2×2 Rubric × Aggregation causal factorial & unnamed-defect transfer (`gpt-6-astra`, `claude-opus-5-5`, `Qwen3.6-27B`) | Part A0 (`ENTAIL_SINGLE` at 1× compute): `V_weak` `0.632->0.018`, `0.228->0.000`, `0.175->0.018`; `V_overc -> 0.000`; both frontier judges pass `Gate_all` 6/6 at 1× compute while human `ΔRPS` passes TOST ±0.02 (`+0.00289`) on Astra & favors violating H1 `94.2%` on Opus (`+0.00737`) | Part A0 **`H22A-rubric-drives-gate` supported**; Part A `H1_MED3` & Part B running overnight |
| **23** | Frontier forced-choice pairwise (`gpt-6-astra`, `claude-opus-5-5` on Exp 19 Lean 245 + RewardBench 611 pairs) | strict-inversion loss, PT vs PW, star-pair separation | **running overnight** |
| **24** | Non-Lean `DICES-350` selection/power & RewardBench `math-prm` 7-judge anatomy (CPU, `$0`) | 24A `HUMAN+PROP` `0.1216 -> 0.0835` (raises `V_ord-V_rep`), decoding TOST FALSIFIED; 24B DICES `31.1%` RPS power (`~731` convs), all 3 Exp 20E Lean pairs `~2,001–2,317` tasks; 24C 7-judge majority strictly inverts `37/447 = 8.28% [5.82%, 10.96%]` | **complete** (`H24C-ensemble-nonzero` supported; `H24A-decoding-tost` falsified) |
| **21** | Prospective frozen selection (`20` one-line Lean 4.37.1 certified tasks, `4` frozen configs, `480` clean judgments) | `0.000` weakening loss across all 4 configs; over-constraining loss `0.500` (`1.00` tie, `gpt-6-astra`) & `0.300 -> 0.200` (`0.60 -> 0.40` tie, `claude-opus-5-5`); pooled `ΔL_overc = +0.034 [-0.300, +0.375]` | **NOT SUPPORTED** (null prospective boundary on 1-line specs) |

---

## Manuscript, Slides, Tech Report & Evidence Artifacts (as of 12-20-2026)

| Artifact | Purpose | Path / Link |
|---|---|---|
| **Evidence Ledger** | Canonical verified metrics, 95% CIs, `Gate_all`, fixed `ATI` weights, and verdicts (`Exps 01–11`) | [docs/STATE_OF_EVIDENCE.md](docs/STATE_OF_EVIDENCE.md) |
| **ICML-27 Paper (canonical since 12-20-2026)** | Anonymous ICML-27 submission (20 pages: main content ends on page 8, within the 8-page limit; Impact Statement, references and appendix follow) [submission PDF](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_submission.pdf); named ICML preprint for SDR/arXiv [preprint PDF](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_preprint.pdf). The older AAAI-27 builds below are kept for history. | [paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/) |
| **AAAI-27 Paper (with appendix, archived)** | AAAI-format build including the appendix (`12` pages); the submission build without appendix is [00_main_aaai_2027_submission_no_appendix.pdf](paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_aaai_2027_submission_no_appendix.pdf) (`8` pages: content ends on page 7, references on pages 7–8) | [paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_aaai_2027.pdf](paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_aaai_2027.pdf) |
| **arXiv Preprint (Full PDF, archived AAAI build)** | Superseded by the ICML preprint above. Named authors + supplementary appendix (`13` pages) | [paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_arxiv.pdf](paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_arxiv.pdf) |
| **Mega Tech Report (PDF)** | Chronological record (`Exps 01–10` ordered by `git log --follow` landing date, `12` pages) | [paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf) |
| **PhD-Defense Slides (Live)** | Stanford crimson 19-slide deck (`14` main + `5` executive backup `BACKUP · 1/5`–`5/5`; Mid QA `2` stages + Mega QA `3` stages closed `11-29-2026`) | [Google Slides Deck](https://docs.google.com/presentation/d/1s5kxKWdi0_FUkuVxSDAvWBG2ewaepplvvLGjMSdCGCs/edit) |
| **Slides Repo Mirror** | Deterministic exports (`.pptx`, `.pdf`, `.txt` with speaker notes, `.sha256.json`) | [slides/aaai27_phd_defense_style/](slides/aaai27_phd_defense_style/) |
| **Google Drive PDF Mirror** | Updated `2026-11-29_correlation-is-not-trust_slides.pdf` & folder (`Agent Sync (human-readable)/correlation-is-not-trust`) | [Slides PDF](https://drive.google.com/file/d/1UXyhE9uVv1SXj48340YlKGwAa1O89lQZ/view) · [Drive Folder](https://drive.google.com/drive/folders/10IuFZUAcPmzNGjixCH0nomuxR6I9Hb2F) |

---

## Original Crux, Hypotheses & Axioms Tested (Nov 24, 2026)

### The crux (Brando, Nov 24 2026)
Original question title (kept for the record): *"is fitting human judgments even a good target for a judge?"* Brando asked on Nov 24 12:18 for *"trustworthy properties"* in the title.
Answer the scientific hypothesis: is fitting human judgments even good? Humans are inconsistent, so do we really want judges (metrics) fitted to them? Axiomatic, fundamental properties of judges and metrics are what seem valuable and interesting to study.

### Hypotheses
`H1`: A judge or metric can correlate highly with human judgments (or dominate strictly proper scoring rules) and still violate basic axiomatic properties, so correlation or proper-score accuracy alone is not sufficient for trust. `H2`: Humans themselves violate some of these properties (inconsistent across repeats, order, wording, rubric/strictness), so fitting humans alone is an unreliable target. Falsifiable: `H1` fails if high-alignment judges pass all properties; `H2` fails if humans pass them all.

### Axiomatic Properties Tested (preregistered across Exps 03–11)
1. Multiset / permutation invariance (`V_ms`) and identifier renaming invariance (`V_rn`: variables `RN_b` and declarations `RN_d`);
2. Monotonicity under theorem weakening (`V_weak`), vacuity (`V_vac`), overconstraint (`V_overc`), and equivalence (`V_equiv`);
3. Implementation-level bug rejection (`V_bug`: an inserted bug must not score `>=` the original);
4. Repeat stability (`V_rep`), batch presentation order invariance (`V_ord`), and formatting / benign verbosity invariance (`V_fmt`, `V_verb`);
5. Gate certification (`Gate_all`) and label-free amortized trust indexing (`ATI_equal`, `ATI_min`, `ATI_cal_rps`).

### Original Inspiration Source
Slides *"Certifying the Formal Judge"* (<https://docs.google.com/presentation/d/1ZYCAQ5gGwmjaipT2nNRTe-mEYxOtgpiLqGogbrgP_Hc/edit?slide=id.g3e67486055a_0_29#slide=id.g3e67486055a_0_29>), slide 2 (Idea 1: human judgments are not sufficient to establish trust in judges, foundational stability properties are needed too; Idea 2: properties as a cheaper alternative; Idea 3: calibrate once, deploy cleanly). Full notes: [docs/PROJECT_IDEA.md](docs/PROJECT_IDEA.md).

---

## Repository Layout & Rebuilding Artifacts

```text
correlation-is-not-trust/
├── AGENTS.md / CLAUDE.md                 # Identical repo rules + agent instructions
├── CITATION.cff                          # Canonical citation metadata
├── NEXT.md / SYNC.md                     # Current hand-off state: NEXT.md (11-30-2026) / SYNC.md (11-29-2026)
├── docs/
│   ├── PROJECT_IDEA.md                   # Original design & Idea 1–3 taxonomy
│   └── STATE_OF_EVIDENCE.md              # Single source of truth for Exps 01–11
├── experiments/
│   ├── README.md                         # Newest-first index of Exps 01–11
│   └── 01_... .. 11_.../                 # PREREG.md, scripts, results, RESULTS.md
├── paper_latex_and_notes/
│   ├── ICML_2027_CorrelationIsNotTrust/  # Canonical ICML-27 LaTeX (anonymous submission + named preprint) since 12-20-2026
│   ├── AAAI_2027_CorrelationIsNotTrust/  # Archived AAAI-27 venue + arXiv LaTeX (superseded by ICML)
│   └── mega_tech_report/                 # Chronological consolidated report (Exps 01–10)
└── slides/
    └── aaai27_phd_defense_style/         # Exported .pptx, .pdf, .txt, .sha256.json
```

### Build Paper & Tech Report PDFs
```bash
# ICML-27 anonymous submission PDF + named preprint PDF (canonical)
bash paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/build.sh

# Archived AAAI-27 builds
make -C paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust all body-only

# Chronological Mega Tech Report PDF
(cd paper_latex_and_notes/mega_tech_report && pdflatex -interaction=nonstopmode -halt-on-error mega_tech_report.tex && pdflatex -interaction=nonstopmode -halt-on-error mega_tech_report.tex)
```

Next steps & open follow-ups: [NEXT.md](NEXT.md) (as of `2026-11-30`) and [SYNC.md](SYNC.md) (as of `2026-11-29`).

---

## Citation (as of 2026-11-29)

```bibtex
@misc{miranda2026correlationisnottrust,
  author = {Miranda, Brando and Koyejo, Sanmi},
  title  = {Correlation Is Not Trust: {LLM} Judges That Match Human Ratings Still Fail Axiomatic Properties},
  year   = {2026},
  note   = {ICML-27 manuscript draft and experimental suite, started 2026-11-24; moved from AAAI-27 to ICML format 2026-12-20},
  url    = {https://github.com/brando90/correlation-is-not-trust}
}
```
Brando Miranda and Sanmi Koyejo. *Correlation Is Not Trust: LLM Judges That Match Human Ratings Still Fail Axiomatic Properties.* 2026. <https://github.com/brando90/correlation-is-not-trust>
