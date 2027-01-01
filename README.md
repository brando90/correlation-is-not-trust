# Correlation Is Not Trust: LLM Judges That Match Human Ratings Still Fail Axiomatic Properties (as of 01-01-2027)

**Status (12-30-2026):** [Anonymous ICML-27 draft](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_submission.pdf) · [Preprint PDF](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_preprint.pdf) · [Numerical replay (Exps 44–58)](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/choice_replay.zip) · [Evidence ledger](docs/STATE_OF_EVIDENCE.md) · [Honest ICML 2027 & Award Assessment (12-30-2026)](docs/HONEST_ICML2027_READINESS_ASSESSMENT_12-30-2026.md) · [Mega Tech Report](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf)

As of 01-01-2027, [Experiment 60](experiments/60_prompt_repetition_sensitivity_start_01Jan2027/RESULTS.md) checks how repeated prompts affect Experiment 58's excess label switching over identical repeats. Holding the 200 observed pair scores fixed, one pair per prompt gives **+3.21 to +9.89 percentage points**. Excluding the eight prompts shared with Experiment 57 gives **+1.12 to +10.34 points**. These ranges bound point estimates under unknown prompt membership. The original pair-bootstrap inference still applies to the original sample.

## Standardized Ranked Experiment Table (as of 12-30-2026)

Sorted by reviewer-defense leverage.

| Rank | Experiment Folder & Commit | Reviewer Objection Tested | Measured Result (n, CI/p) | Section/Appendix Placement |
|---:|---|---|---|---|
| 1 | [`experiments/56_controlled_reasoning_ablation_and_frontier_bare_start_29Dec2026/`](experiments/56_controlled_reasoning_ablation_and_frontier_bare_start_29Dec2026/RESULTS.md) (`f11a626`) | Does native `<think>` erase the accuracy-versus-invariance split on identical weights? | `Qwen3-14B` `vLLM T=0 bf16`: RewardBench (RB) 1-call acc `+18.62` pp (`77.4->96.0%`, n=`200`, Bonferroni `m=4` `[+13.50,+24.03]`; worst-case `[+9.25,+28.00]` pp) while Arena label switches persist (`+12.50% [9.38,17.75]`, N=`400`) and Elo drift `29.8 [22.2,67.5]`. `H56B` CONFIRMED. | Main body §6b; Appendix readout; Fig. `fig:exp56` |
| 2 | [`experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/`](experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results.md) (`e106014` PREREG) | Is Exp 57's remaining preference-arm native-think excess stable at larger `n`? | Pair-ID-disjoint `n=200` preference cohort (`187` distinct prompts; `8` prompts also in Exp 57), same shared prompt/`Qwen3-14B`/`vLLM T=0 bf16`, `2,000/2,000` calls (`1,996` valid). Native conservative excess `+7.75` pp, nominal `[+4.25,+13.25]`, Bonferroni `m=2` `[+3.75,+14.00]`. `H58A` RETAINED, `H58B` SUPPORTED, joint `H58` SUPPORTED. Does not remeasure the verifiable arm. | Main body §6b; Appendix readout; Fig. `fig:exp58` |
| 3 | [`experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/`](experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results.md) (`91275de` PREREG) | Is Exp 56 only an Arena-vs-RB domain/prompt confound? | Shared-prompt split, `Qwen3-14B` `vLLM T=0 bf16`, `2,000/2,000` calls (`1,982` valid), `n=100` pairs per arm. `H57B` SUPPORTED: verifiable acc `+14.75` pp (`82.0->96.75%`, nominal `[+9.375,+20.50]`, Bonferroni `m=3` `[+8.25,+21.96]`). `H57A` ELIMINATED_OR_NOT_ESTABLISHED: preference native excess Bonferroni `[+1.66,+12.50]` pp, lower bound `<= 3.0`. `H57C` Bonferroni `[-6.50,+19.00]` pp and joint `H57` NOT_SUPPORTED. Benchmark family and prompt template were held fixed; task domain and verifiability still varied together. | Appendix readout; Fig. `fig:exp57` |
| 4 | [`experiments/53_multifamily_unseen_helpsteer2_forecast_and_generation_start_27Dec2026/`](experiments/53_multifamily_unseen_helpsteer2_forecast_and_generation_start_27Dec2026/RESULTS.md) | Can proper-score superiority coexist with generated-choice instability on unseen HelpSteer2? | `H53` PARTIAL (`2/5` modal, `3/5` expected). `Gemma-3-27B` `ΔLENGTH=+0.0199 [+0.0117,+0.0283]`; switches `+19.69` pp vs `0%` repeats (n=`400`). | Main body abstract / §6 |
| 5 | [`experiments/54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026/`](experiments/54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026/RESULTS.md) | Do label swaps move deployed Arena Elo and objective RB accuracy? | Arena `18.6–44.3` mean `|ΔElo|` (N=`1,000`); RB flips `+8.2–66.7` pp (n=`611`); 4-way acc `+1.7–7.7` pp. `H54A` PARTIAL, `H54B` SUPPORTED `3/4`. | Main body §6b |
| 6 | [`experiments/55_cot_arena_leaderboard_and_objective_truth_start_28Dec2026/`](experiments/55_cot_arena_leaderboard_and_objective_truth_start_28Dec2026/RESULTS.md) | Does production chain-of-thought (CoT) judging remove the failure, including two complete frontier labs? | `Gemma-3-27B` CoT Arena Elo `21.7` vs `2.4` repeat; both `gpt-6-astra` and `claude-opus-5-5` `0/100` RB switches yet `+6.25` pp excess Arena text-position swaps (`[+2.19,+10.62]`, `[+1.88,+10.62]`). | Main body §6b; Fig. `fig:exp55` |
| 7 | [`experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/`](experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/RESULTS.md) + [`experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/`](experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/RESULTS.md) | Do judges that beat a constant ranked probability score (RPS) still fail Lean axioms? | `29/56` beat `CONST` RPS yet `17/29` fail weakening and `25/29` fail raw repeats; prospective frontier labs beat `CONST` and human leave-one-rater-out (LORO) yet fail orthogonal axioms. | Main body §§3–4 |
| 8 | [`experiments/25_formal_impossibility_theorems_proper_scores_vs_axioms_start_23Dec2026/`](experiments/25_formal_impossibility_theorems_proper_scores_vs_axioms_start_23Dec2026/RESULTS.md) | Why can strictly proper scores miss axiomatic failures? | Lean 4.18.0, `0 sorry`, `7/7` standard axioms; quadratic excess RPS vs linear probe gap. | Main body theory |
| 9 | [`experiments/32_clean_natural_helpsteer2_multi_family_and_adjudication_start_25Dec2026/`](experiments/32_clean_natural_helpsteer2_multi_family_and_adjudication_start_25Dec2026/RESULTS.md) | Does the phenomenon survive natural unedited HelpSteer2 pairs? | Frontier and `3/4` open-weight families beat `CONST` RPS yet fail natural mixed-batch pairs (`24–60%`). | Main body / appendix |
| 10 | [`experiments/50_crossed_dialogue_choices_start_26Dec2026/`](experiments/50_crossed_dialogue_choices_start_26Dec2026/RESULTS.md) | Does generated label-switch excess transfer to Helpful Base dialogues? | `+20.78` pp `[18.34, 23.22]` (n=`800`, `7,200/7,200` readable). | Appendix readout |
| 11 | [`experiments/51_rater_removal_bounds_start_26Dec2026/`](experiments/51_rater_removal_bounds_start_26Dec2026/RESULTS.md) | Can missing rater identities reverse the ratings-versus-votes comparison? | Voter-removal bounds `[-12.65, +3.83]` pp on `7,523` prompts. | Main body Fig. `fig:remove` |

**Falsifiable readiness verdict (12-30-2026):** ICML 2027 **`6.4–7.1/10`**, true target venue **ICML 2027 Main Track**, Award **NO** (`<0.3%`). Single `#1` blocker experiment for the next wave: a larger-`n` verifiable-arm follow-up of [`experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/`](experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results.md) `H57C`, because [`experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/`](experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results.md) established preference-arm native-think excess stability but did not remeasure the verifiable arm.

**New 12-27 to 12-30-2026 Wave (Exps 53–58, `89,175` logged calls = `81,983` valid parses + `7,192` invalid/truncated parses, `$0.00` extra spend):**
- **[Experiment 58](experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results.md) (Larger-n preference-arm native-think excess follow-up, `2,000/2,000` calls, disjoint `n=200`):** Same shared prompt, `Qwen3-14B` weights, and `vLLM T=0 bf16` as Exp 57; Exp 57 preference IDs excluded. Native `<think>` conservative excess switches **`+7.75` pp** (nominal `[+4.25, +13.25]`, Bonferroni `m=2` `[+3.75, +14.00]`; `H58A` **RETAINED**, `H58B` **SUPPORTED**, joint `H58` **SUPPORTED**). Native think also raised 1-call accuracy `73.25% -> 84.4375%` (`+11.1875` pp, Bonferroni `[+6.499, +16.25]`). Truncation `4/1,000`. This closes the Wave 3 preference-arm power gap and does not restore `H57C` or joint `H57`.
- **[Experiment 57](experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results.md) (Within-RewardBench verifiability split under a shared preference prompt, `2,000/2,000` calls, `n=100` pairs per arm):** Holds RewardBench family, prompt template, `Qwen3-14B` weights, and `vLLM T=0 bf16` fixed; task domain and verifiability still varied together. Native `<think>` raised verifiable 1-call accuracy **`+14.75` pp** (`82.0% -> 96.75%`, nominal `[+9.375, +20.50]`, Bonferroni `[+8.25, +21.96]`; `H57B` **SUPPORTED**) but preference-arm native-think excess switches had Bonferroni interval **`[+1.66, +12.50]` pp**, lower bound below the pre-registered `3.0` pp bar (`H57A` **ELIMINATED_OR_NOT_ESTABLISHED**; `H57C` Bonferroni `[-6.50, +19.00]` pp and joint `H57` **NOT_SUPPORTED**). Native think also reduced preference excess switches versus bare (`+16.0 -> +6.5` pp; paired Bonferroni `[-18.0, -1.0]`).
- **[Experiment 56](experiments/56_controlled_reasoning_ablation_and_frontier_bare_start_29Dec2026/RESULTS.md) (Controlled Same-Weights Decoding/Reasoning-Regime Ablation `18,000` `vLLM T=0` calls + Matched Frontier Bare-Letter Baseline `800` calls — Task-Verifiability Dissociation):** Separates decoding/reasoning regime (`prompt + enable_thinking + max_tokens` `16 -> 512 -> 2048`) from model weights and harness. On identical **`Qwen3-14B`** weights (`vLLM T=0 bf16`), enabling native **`<think>`** (`max_tokens=2048`) lifts objective verifiable `RewardBench` (`n=200`) 1-call accuracy by **`+18.62` pp** (primary `0.5`-tie imputation, Bonferroni `m=4` `[+13.50, +24.03]`, `77.4% -> 96.0%`, 4-way `98.5%`; **worst-case identification bounds `92.88%–99.13%`, paired Bonferroni `[+9.25, +28.00]` pp**; `math-prm` inversions `10/100 -> 0/100` observed, `[0, 3]/100` incl. unresolved; switch drop `[-41.25, -4.75]` pp) while open-ended `Chatbot Arena 140k` (`N=400`) label-swap switching (**`+12.50% [9.38, 17.75]`** vs. `+13.50%` bare; Bonferroni `[-6.19, +6.00]` pp) and Bradley-Terry Elo drift (**`29.8 [22.2, 67.5]`** vs. `11.4` repeat, paired `+18.4 [+3.1, +50.8]`, `2/28` inv.) **persist** (`H56B` decoupling **CONFIRMED**). **`Qwen3.6-27B`** replicates no-think Arena drift (`26.9` bare, `23.1` CoT, `4/28` inv.) and exposes verbose `<think>` `2,048`-token truncation (`6.6%` Arena, `22.2%` RB unclosed `<think>`, `734/1,000` valid -> full-cohort `0.5`-tie RB `86.9%`, id bounds `73.75%–100.00%`; outcome-dependent complete 5-of-5 pairs: `120/200` RB [`37` math + `83` code] `100.0%` acc / `0.00%` sw. vs. `325/400` Arena `+5.69%` sw., `28.6` vs. `9.0` repeat Elo). On `N=160` Arena, bare-letter **`gpt-6-astra`** (`800/800` valid) still shows statistically significant **`+3.44` pp `[+0.94, +6.25]`** excess label switching (`CoT - Bare = -2.19 [-5.63, +0.63]` pp), isolating visible CoT vs. bare output while confirming scale/post-training drives most of the open-vs.-frontier gap.
- **[Experiment 55](experiments/55_cot_arena_leaderboard_and_objective_truth_start_28Dec2026/RESULTS.md) (Production Chain-of-Thought Judging on Arena 140k & RewardBench — Persistent Open-Weight Drift vs. Two Complete Frontier Labs, `10,655/10,655` calls):** Matched `max_tokens=512` CoT on flagship **`Gemma-3-27B`** (`8,055/8,055`) lifts accuracy (`64.5 -> 65.4%` Arena, `80.8 -> 84.0%` RB; `86.4%` 4-way) yet retains persistent Arena Elo drift (`21.7 [15.1, 38.8]` vs. `2.4` repeat, paired `+19.3 [+12.0, +36.7]`; `+9.50` pp switches) & `+6.71` pp RB switches (`22/447` inv.). Across **both complete frontier labs** (`gpt-6-astra` `1,300/1,300` & `claude-opus-5-5` `1,300/1,300`, `100%` valid on `N=160` Arena + `n=100` RB), pure label-name swaps are statistically indistinguishable from repeat noise (`+1.25 [-1.56, +4.06]` Astra; `0.00 [-3.44, +3.13]` Opus; Elo `12.4` vs `15.8` & `28.1` vs `26.0`, both inconclusive) and both hit **`100.0%` (`0/100` switches, `CP95 <= 3.62%`)** on RB — **yet both retain an identical `+6.25` pp excess Arena text-position swap rate** above repeats (`[+2.19, +10.62]` Astra, `[+1.88, +10.62]` Opus; Opus Arena acc `66.9 -> 67.2%`; Astra `53.8 -> 53.4%` reflects `--effort low` brevity preference: `41.8%` longer-response choice vs. `57.0%` human Arena).
- **[Experiment 53](experiments/53_multifamily_unseen_helpsteer2_forecast_and_generation_start_27Dec2026/RESULTS.md) (5-Family Unseen `HelpSteer2` `n=400`, zero overlap; `H53` `PARTIAL` [`2/5` modal, `3/5` expected]):** Flagship **`Gemma-3-27B`** (`ΔLENGTH=+0.0199 [+0.0117, +0.0283]`) and **`Qwen2.5-7B`** (`ΔLENGTH=+0.0111 [+0.0025, +0.0195]`) clear all three simultaneous 95% Bonferroni cutoffs (`CONST`, `LENGTH`, switch excess; `SURFACE` marginal) on modal digits (`+19.69` / `+13.06` pp switches vs `0%` repeats), and **`Llama-3.1-8B`** (`+65.38` pp switches) clears on expected ratings (`3/5` families).
- **[Experiment 54](experiments/54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026/RESULTS.md) (Chatbot Arena 140k Deployment Leaderboard Harm [`H54A` `PARTIAL`] + Objective Verifiable RewardBench [`H54B` `SUPPORTED`]):** On `1,000` unseen Arena battles (`8` LLMs), pure `A`/`B` label swaps distort Bradley-Terry Elo by **`18.6–44.3` mean `|ΔElo|`** (`3/28` inv. on `Qwen2.5-7B`, $\tau$ `0.786 -> 0.571`; `0/4` top-1 flips). On **`611` objective verifiable math/code pairs**, `3/4` families flip `+8.2–66.7` pp, while **4-way `(order × label)` symmetrization** zeroes algebraic Elo drift (`0.0`) and boosts objective acc `+1.7–7.7` pp hard-vote (`+3.7–14.0` pp logprob margins).

---

## Ranked Experiment Impact Guide for ICML 2027 (Sorted Highest-to-Lowest Priority, Exps 01–56)

*Curated for human vacation review: which experiments earn scarce Pages 1–8 main-body space vs. Appendix vs. Archive, ranked by scientific impact and reviewer-2 defense.*

### Tier 1 — Core Main-Body Pillars (`[9–10/10]` — Put in Pages 1–8)

| Rank | Score | Exp(s) | Domain / Contribution | Headline Verified Result | Why It Belongs in the Main Body |
|---:|---:|---|---|---|---|
| 1 | `[10/10]` | **[Exp 56](experiments/56_controlled_reasoning_ablation_and_frontier_bare_start_29Dec2026/RESULTS.md)** | Controlled same-weights `2×3` decoding/reasoning ablation (`18,000` `vLLM T=0` calls) + matched bare `gpt-6-astra` (`800` calls) | **`Qwen3-14B` `native_think` confirms `H56B` task-verifiability dissociation:** `+18.62` pp verifiable RB acc (`77.4->96.0%`, worst-case Bonferroni `[+9.25,+28.00]` pp, `[0,3]/100` math inv.) while Arena label switches (`+12.50%` vs `+13.50%` bare) and Elo drift (`29.8`, `+18.4` above rep.) persist; `Qwen3.6-27B` replicates drift & exposes `22.2%` `2,048`-tok `<think>` truncation; bare `gpt-6-astra` still switches `+3.44 [+0.94,+6.25]` pp. | The paper's sharpest mechanism result: separates decoding/reasoning regime from weights and harness, showing *when* test-time compute helps (verifiable math/code) vs. leaves leaderboard drift intact (open-ended preferences). |
| 2 | `[10/10]` | **[Exp 53](experiments/53_multifamily_unseen_helpsteer2_forecast_and_generation_start_27Dec2026/RESULTS.md)** | 5-family unseen `HelpSteer2` (`n=400`, `0` overlap) | `H53` `PARTIAL` (`2/5` modal, `3/5` exp.): `Gemma-3-27B` & `Qwen2.5-7B` simultaneously beat `CONST` & `LENGTH` (plus marginal `SURFACE`) `RPS` yet switch `+19.7` / `+13.1` pp on label swaps (`0%` repeats); `Llama-3.1-8B` passes on expected ratings (`+65.4` pp). | Directly answers the #1 ICML reviewer objection: proves proper-score superiority over strong baselines coexists with greedy generated-choice instability across strong unseen families. |
| 3 | `[10/10]` | **[Exp 54](experiments/54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026/RESULTS.md)** | Chatbot Arena 140k (`n=1,000`) + Objective `RewardBench` (`n=611`) | `H54A` `PARTIAL` (`4/4` Elo `>5`, `2/4` `>10`pp): pure label swaps shift Arena Bradley-Terry Elo by `18.6–44.3` (`3/28` flips on Qwen, CIs include `0`). `H54B` `SUPPORTED` (`3/4`): objective math/code flips `+8.2–66.7` pp; 4-way symmetrization sets Elo drift to `0` & boosts objective acc `+1.7–7.7` pp hard-vote (`+3.7–14.0` pp logprob margin). | Proves real **deployment-level leaderboard harm** AND eliminates human-subjectivity critiques via 100% objective verifiable math/code ground truth, plus validates 4-way symmetrization. |
| 4 | `[9.5/10]` | **[Exp 55](experiments/55_cot_arena_leaderboard_and_objective_truth_start_28Dec2026/RESULTS.md)** | Production CoT on Arena 140k & `RewardBench` (`Gemma-3-27B` + BOTH complete frontier labs `gpt-6-astra` & `claude-opus-5-5`, `10,655/10,655`) | `Gemma-3-27B` CoT lifts objective acc `80.8->84.0%` yet retains `21.7` Arena `\|ΔElo\|` (`9.1×` repeat) & `+6.71` pp RB switches; BOTH frontier labs show repeat-comparable Arena label swaps (`+1.25` / `0.00` pp) & hit `100%` (`0/100`) RB yet BOTH retain `+6.25` pp excess Arena text-position flips (`[+2.19,+10.62]`, `[+1.88,+10.62]`). | Preempts the CoT objection across open-weight and two complete frontier labs, uncovering replicated frontier text-position bias. |
| 5 | `[9.5/10]` | **[Exp 07](experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/RESULTS.md)** + **[Exp 10](experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/RESULTS.md)** | Lean 4 retrospective (`56` configs) + prospective zero-exposure (`gpt-6-astra`, `claude-opus-5-5`) | `29/56` beat `CONST` `RPS` yet `17/29` fail weakening & `25/29` fail raw repeats; both prospective frontier labs beat `CONST` & human `LORO` yet fail orthogonal axioms (`V_weak=0.632` Astra; `V_ord=0.244` Opus). | Anchor formal-verification pillar: compiler-checked ground truth where semantic defects are unambiguous. |
| 6 | `[9.5/10]` | **[Exp 25](experiments/25_formal_impossibility_theorems_proper_scores_vs_axioms_start_23Dec2026/RESULTS.md)** | Machine-checked Lean 4.18.0 theory (`0 sorry`, `7/7` standard axioms) + Proposition 1 | Proves off-support blindness, on-support ceiling Bayes-optimality, quadratic excess `RPS` vs. linear probe gap, explaining `4×–280×` empirical power ratios. | Gives the paper a clean theoretical backbone explaining *why* strictly proper scores miss axiomatic failures. |
| 7 | `[9/10]` | **[Exp 13](experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/results.md)** | `DICES-350` conversational safety (`5` models + `T=0` greedy) | `4/5` beat `CONST_train` on `RPS`; greedy `T=0` cuts `V_rep` `0.16->0.01` while retaining deterministic excess `V_ord=+0.100 (p=0.006)` & `V_rn=+0.070 (p=0.047)`. | Proves the phenomenon extends to safety ratings (`123` human raters/item) even at greedy `T=0`. |
| 8 | `[9/10]` | **[Exp 32](experiments/32_clean_natural_helpsteer2_multi_family_and_adjudication_start_25Dec2026/RESULTS.md)** + **[Exp 27](experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/RESULTS.md)** | `HelpSteer2` factual correctness (`6` model families: `2` frontier + `4` direct-API `vLLM T=0`) | Frontier & `3/4` open-weight beat `CONST` on `RPS` (`V_rep=0.000`) yet fail synthetic contradictions (`42–56%`) & clean mixed-batch natural pairs (`24–60%`, `V_ord=22–66%`). | Establishes cross-domain generality on natural unedited pairs with zero CLI-wrapper confound. |
| 9 | `[9/10]` | **[Exp 50](experiments/50_crossed_dialogue_choices_start_26Dec2026/RESULTS.md)** + **[Exp 48](experiments/48_transfer_to_dialogues_start_26Dec2026/RESULTS.md)** | External transfer to `800` Helpful Base dialogues | `+20.78` pp `[18.34, 23.22]` generated label-switch excess (`7,200/7,200` readable); 2-order combining still leaves `131/1,600` strict label reversals & shows no clear gain over expected ratings or length fallback. | Clean out-of-distribution dialogue transfer + sharp two-call budget comparison. |
| 10 | `[9/10]` | **[Exp 34](experiments/34_matched_decision_loss_and_judge_selection_start_25Dec2026/RESULTS.md)** + **[Exp 33](experiments/33_decoupled_two_channel_axiom_certified_judging_start_25Dec2026/RESULTS.md)** | Matched decision loss & Decoupled Two-Channel Judging (`DCJ`) | Separating score & verification channels cuts matched Lean bug loss by `0.338` (Astra) / `0.284` (Opus); `bs=1` removes batch order by design; natural-pair checklist gain is inconclusive (`0/6`). | Honest constructive-mitigation boundary: shows where decoupling wins (Lean) and where naive checklists fail (natural pairs). |
| 11 | `[8.5/10]` | **[Exp 51](experiments/51_rater_removal_bounds_start_26Dec2026/RESULTS.md)** + **[Exp 01](experiments/01_human_inconsistency_dices350/RESULTS.md)** | Human target noise & partial identification (`H2`) | `DICES-350` single-rater `r=0.479`; Lean Wave 2 non-ceiling disagreement `88.6%`; `HelpSteer2` voter-removal bounds span `[-12.65, +3.83]` pp across `7,523` prompts (`25,501` votes). | Rigorous human-ceiling & partial-identification analysis that preempts naive "just fit humans" objections. |

### Tier 2 — High-Value Supporting Evidence (`[7–8/10]` — Put in Appendix / Compact Main Table)

| Rank | Score | Exp(s) | Takeaway & Rationale |
|---:|---:|---|---|
| 12 | `[8/10]` | **[Exp 22](experiments/22_rubric_vs_aggregation_2x2_and_unnamed_defect_transfer_start_23Dec2026/results.md)** + **[Exp 29](experiments/29_helpsteer2_rubric_patching_and_adversarial_transfer_start_23Dec2026/RESULTS.md)** | **Rubric whack-a-mole & non-Lean patching failure:** Naming Lean defects passes `Gate_all` at `1×` compute yet leaves unnamed `V_bug=68–73%`; patching `HelpSteer2` worsens human `RPS` (`+0.016/+0.020`) with n.s. monotonicity gain. Essential for showing why prompt engineering fails. |
| 13 | `[8/10]` | **[Exp 19](experiments/19_pairwise_forced_choice_no_ceiling_strict_inversions_start_14Dec2026/RESULTS.md)** + **[Exp 23](experiments/23_frontier_forced_choice_pairwise_lean_and_rewardbench_start_23Dec2026/results.md)** + **[Exp 24C](experiments/24_nonlean_dices_selection_power_and_cross_domain_stress_tests_start_23Dec2026/results.md)** | **Ceiling-free capability boundary:** Open-weight 7-judge majority strictly inverts `8.28%` of `math-prm`, whereas frontier pairwise gets `0/447` (Astra) & `2/447` (Opus). Crucial honesty boundary preventing overclaiming. |
| 14 | `[8/10]` | **[Exp 18](experiments/18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026/RESULTS.md)** + **[Exp 20](experiments/20_reviewer2_cpu_stress_tests_start_20Dec2026/RESULTS.md)** + **[Exp 24B](experiments/24_nonlean_dices_selection_power_and_cross_domain_stress_tests_start_23Dec2026/results.md)** | **Power & selection uncertainty:** Human-metric judge selection is inconclusive on `n=15` Lean tasks (`RPS` modal pick wins `36.5%`), because separating `ΔRPS=0.001` needs `~2,239` human tasks vs `8` Lean tasks (`280×`; `4.0×` on `DICES-350`). |
| 15 | `[7.5/10]` | **[Exp 44](experiments/44_multifamily_replication_start_26Dec2026/RESULTS.md)** + **[Exp 47](experiments/47_generated_verdicts_start_26Dec2026/RESULTS.md)** + **[Exp 52](experiments/52_joint_forecast_and_generation_start_26Dec2026/RESULTS.md)** | **Small-model (`1.7B–7B`) matched readout & generation checks:** `Qwen2.5-3B/7B`, `Phi-3.5-mini`, `SmolLM2-1.7B` confirm `+27–62` pp label switches; now strengthened by Exp 53's unseen 5-family (`27B`) replication. |
| 16 | `[7.5/10]` | **[Exp 35](experiments/35_tie_breaking_transfer_on_lean_start_25Dec2026/RESULTS.md)** + **[Exp 36](experiments/36_comparisons_without_a_gold_file_start_25Dec2026/RESULTS.md)** + **[Exp 45](experiments/45_matched_comparison_budgets_start_26Dec2026/RESULTS.md)** | **Tie-only routing policy:** Comparing only tied scores cuts error on Lean (`-0.131/-0.180`) and edited `HelpSteer2` (`-5.0` pp), but is inconclusive on natural pairs (`0.86` pp) and vs. uniform budget (`5.84 [-3.12, 14.79]`). |
| 17 | `[7/10]` | **[Exp 41](experiments/41_abstention_and_order_start_25Dec2026/RESULTS.md)** + **[Exp 28A](experiments/28_mitigations_cross_family_ensemble_abstention_and_effort_ablation_start_23Dec2026/RESULTS.md)** + **[Exp 40](experiments/40_lean_ensemble_ratings_start_25Dec2026/RESULTS.md)** | **Ensembles & abstention stability:** Cross-family `min`/`mean` preserve human `RPS`; exact-agreement abstention removes flips on accepted items yet changes *who gets an answer* on `19/100` DICES & `22/100` HS2 items. |
| 18 | `[7/10]` | **[Exp 04](experiments/04_vb_fsc_equivalence_invariance_and_gaming_violations/RESULTS.md)** + **[Exp 11](experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/RESULTS.md)** + **[Exp 14](experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/results.md)** | **Deployed `FSC` equivalence & open-weight Lean replication:** Deployed `M1` flips `62–75%` on equivalent specs; `Qwen3.6-27B` replicates Exp 10 on Lean; `ENTAIL_MED3` proves gate reachability. |

### Tier 3 — Diagnostic Controls, Null/Scope Boundaries & Superseded/Archive (`[3–6/10]` — Keep in Appendix/Repo Only)

| Score | Exp(s) | Why Keep in Appendix / Archive Only (Do Not Spend Main-Body Space) |
|---:|---|---|
| `[6/10]` | **Exps 03, 06, 30, 31, 37, 38, 42, 43, 46** | Foundational stepping stones or sub-studies superseded/absorbed by cleaner later experiments (e.g., Exp 03 -> Exp 07; Exp 31 -> Exp 32; Exp 37/42/43 -> Exps 44/50/53; Exp 46 -> Exp 51; Exp 30 synthetic pairwise & Exp 38 preference check are useful 1-sentence appendix controls). |
| `[5/10]` | **Exps 12, 21, 26, 39, 49** | Important **negative/null scope boundaries** (Exp 12 prospective `ATI` falsified; Exp 21/26 null on one-line Lean specs; Exp 39 unstable dev selection; Exp 49 Phi prefix failure). Cite in 1 line each in Limitations/Appendix to show scientific discipline. |
| `[3–4/10]` | **Exps 02, 05, 08, 09, 15, 16, 17** | Early pilots, untestable proper-score arms (`05, 08`), superseded fixed-pick analysis (`17 -> 18`), partial panels (`15`), or sibling-repo pointer (`16`). Keep archived in `experiments/` for full preregistration transparency. |

---

## Recent Experiment Summaries (12-25 to 12-26-2026)

On 800 Helpful Base dialogues, Qwen2.5 7B changed its generated choice on 681/3,200 label exchanges and 4/800 identical repeats. The excess was 20.78 percentage points [18.34, 23.22]. The two-order margin reduced error by 3.00 points [1.44, 4.58] on a separate dialogue test but required two calls. Its error was similar to that of using two expected ratings.

[Experiment 52](experiments/52_joint_forecast_and_generation_start_26Dec2026/RESULTS.md) · On the same 200 HelpSteer2 prompts, Qwen 7B beat the constant and changed its generated choice on 223/800 label exchanges versus 1/200 repeats. The improvement over a length-only rating forecast remains uncertain (12-26-2026).

[Experiment 22B recovery](experiments/22_rubric_vs_aggregation_2x2_and_unnamed_defect_transfer_start_23Dec2026/RECOVERY_22B_QWEN.md) completed Qwen3.6-27B on all 279 Lean probes. Scores changed on 3/38 renamings and 26/45 reversals. The other two judges remain incomplete (12-26-2026).

[Experiment 51](experiments/51_rater_removal_bounds_start_26Dec2026/RESULTS.md) · After removing a voter, ratings could give 12.65 points fewer errors or 3.83 points more. Rater identities are missing (12-26-2026).

[Experiment 50](experiments/50_crossed_dialogue_choices_start_26Dec2026/RESULTS.md) · On 800 additional dialogues, Qwen 7B switched generated choices 20.78 points more often after relabeling than repetition. The joint claim for two calls remains unresolved (12-26-2026).

[Experiment 49](experiments/49_verdict_prefix_start_26Dec2026/RESULTS.md) · Prefilling a verdict reduced valid single letters from 21/400 to 0/400 for Phi. Retain every original failure. (12-26-2026)

[Experiment 48](experiments/48_transfer_to_dialogues_start_26Dec2026/RESULTS.md) · Across 800 dialogues, relabeling added 38.00 points of choice changes. Combining two orders cut error by 3.00 points but showed no clear gain over two expected ratings. (12-26-2026)

[Experiment 47](experiments/47_generated_verdicts_start_26Dec2026/RESULTS.md) · With greedy generation, Qwen switched on 312/800 label exchanges. Phi had only 92 fully readable comparisons. (12-26-2026)

[Experiment 46](experiments/46_held_out_human_preference_votes_start_26Dec2026/RESULTS.md) · Ratings and preferences came from linked annotation tasks. The archived error difference cannot establish an advantage for new people. (12-26-2026)

[Experiment 45](experiments/45_matched_comparison_budgets_start_26Dec2026/RESULTS.md) · For four judges on 86 matched pairs, routing on ties beat length on ties. Its gain over uniform allocation remained uncertain. (12-26-2026)

[Experiment 44](experiments/44_multifamily_replication_start_26Dec2026/RESULTS.md) · A label exchange changed the chosen answer 317, 498 and 477 times per 800 comparisons for Qwen, Phi and SmolLM2 respectively. Qwen and Phi also beat the constant rating forecast. (12-26-2026)

[Experiment 43](experiments/43_counterbalanced_choices_start_26Dec2026/RESULTS.md) found that Qwen chose B on 330/384 comparisons (85.94% [78.65, 92.19]) on 48 new prompts with balanced field, instruction and allowed-output order. Comparing only ties gave 47.40% error versus 43.23% for always comparing. The difference, +4.17 points [−5.21, 13.54], is inconclusive. [Dated results document](https://docs.google.com/document/d/1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w/edit) (12-26-2026).

[Experiment 42](experiments/42_choice_label_reversal_start_25Dec2026/RESULTS.md) found that Qwen chose different answers across two sequential layouts on 274/400 presentations (68.5% [63.25%, 73.75%]) (12-25-2026).

[Experiment 41](experiments/41_abstention_and_order_start_25Dec2026/PREREG.md) found that whether the judges answered changed on 19/100 DICES and 22/100 HelpSteer2 items after reversing batches (12-25-2026).

[Experiment 40](experiments/40_lean_ensemble_ratings_start_25Dec2026/PREREG.md) tests whether combining judge scores preserves the accuracy of human rating forecasts on the same Lean tasks (12-25-2026).

[Experiment 39](experiments/39_judge_selection_uncertainty_start_25Dec2026/RESULTS.md) found that judge selection by observed preference loss was unstable across development samples (12-25-2026).

[Experiment 38](experiments/38_independent_preference_check_start_25Dec2026/README.md) found that separate human preferences supported the higher correctness rating on ten disputed pairs and ten controls (12-25-2026).

[Experiment 37](experiments/37_fresh_human_preferences_start_25Dec2026/RESULTS.md) measured 31.00% error comparing only ties, 33.25% using scores and 45.00% using direct comparisons. The 14.00-point gain [9.75, 18.25] is against a judge that picked B 91% of the time (12-25-2026).

**Earlier comparisons (12-25-2026).** A strong human-rating forecast can coexist with a bad decision. In [Experiment 34](experiments/34_matched_decision_loss_and_judge_selection_start_25Dec2026/RESULTS.md), keeping strict scores instead of comparing every natural response pair increased GPT-6 Astra's error by 4.02 percentage points [0.57, 8.05] on 87 prompts. [Experiment 35](experiments/35_tie_breaking_transfer_on_lean_start_25Dec2026/RESULTS.md) found lower loss from breaking ties on Lean, where an exact match to the supplied reference would solve all 169 pairs. These are retrospective tests. See the [review record](experiments/35_tie_breaking_transfer_on_lean_start_25Dec2026/review/ICML_READINESS.md), [dated Google Doc](https://docs.google.com/document/d/1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w/edit) and [offline score replay](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/matched_replay.zip).

[Experiment 36](experiments/36_comparisons_without_a_gold_file_start_25Dec2026/RESULTS.md) removes the supplied reference. Across four greedy vLLM judges, comparing only ties reduced error by 5.00 percentage points [2.75, 7.50] on 50 edited pairs versus always comparing. On 87 natural pairs the estimate was inconclusive at 0.86 points [−1.87, 3.45].

**Main question being de-risked:** Do judge LLMs and judge agents that match or outperform human raters on proper scores (`RPS`, `CE`), the distribution distance `TVD`, or rank correlation still fail foundational axiomatic trust properties—and are human rater pools themselves consistent enough to serve as the sole validation target?

As of 12-31-2026, [Experiment 59](experiments/59_verifiable_native_think_replication_start_31Dec2026/PREREG.md) tests whether native thinking leaves less excess label switching on verifiable pairs than on preference pairs under the same judge conditions, probing whether correctness gains predict invariance.

[Full experiment index](experiments/README.md) · [Open work](NEXT.md)

**Quick Links:** [ICML-27 Anonymous Submission PDF (34p)](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_submission.pdf) · [ICML Preprint PDF (34p, SDR/arXiv)](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_preprint.pdf) · [Mega Tech Report (63p, 58 results)](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf) · [Live Google Slides (19p)](https://docs.google.com/presentation/d/1s5kxKWdi0_FUkuVxSDAvWBG2ewaepplvvLGjMSdCGCs/edit) · [Slides Drive PDF (19p)](https://drive.google.com/file/d/1UXyhE9uVv1SXj48340YlKGwAa1O89lQZ/view) · [Slides Repo Exports](slides/aaai27_phd_defense_style/) · [Evidence Ledger](docs/STATE_OF_EVIDENCE.md) · [Google Drive PDFs](https://drive.google.com/drive/folders/10IuFZUAcPmzNGjixCH0nomuxR6I9Hb2F)

**Sibling Repo Boundary (never mix experiments):**
- `brando90/correlation-is-not-trust` (this repo): axiomatic failures & human ceiling despite high human alignment.
- [`brando90/judges-dont-need-psychometrics-or-corr`](https://github.com/brando90/judges-dont-need-psychometrics-or-corr): `CE`/`RPS` vs. correlation as training/selection objective.
- [`brando90/judge-reference-anchoring`](https://github.com/brando90/judge-reference-anchoring): reference-anchoring bias against valid non-matching solutions.

---

## Early experiments (01–24). See the [full index](experiments/README.md) for 25–36

Full numbers, 95% intervals, harnesses, models, and negative controls live in [`docs/STATE_OF_EVIDENCE.md`](docs/STATE_OF_EVIDENCE.md) and [`experiments/README.md`](experiments/README.md).

| Exp | Setting & Harness / Model Coverage | Headline Metric (`[95% CI]`; Exp 01: across-rater / split-half intervals) | Verdict |
|---|---|---|---|
| **01** | `DICES-350` (`350` items, `123` raters) | Pool split-half `r = 0.952` hides single rater `r = 0.479 [0.089, 0.671]`; binary agree `0.732 [0.355, 0.876]` | `H2` cross-rater **supported** |
| **02** | `Qwen2.5-Instruct` `1.5B–14B`, `MATH-500` | `Spearman(C, P2) = -0.98`, `Spearman(C, P1) = -0.93` (`n=8`; shares gold bit, no humans) | **Mixed / no claim** |
| **03** | `56` logged configs (`50` `vb103_judge` + `6` `terminus2`) + `4` controls; Lean 4 pool | `22/22` with `rho_heldout >= 0.70` meet one or both failure criteria (18/22 raw repetition, 12/22 median weakening); human exact agree `0.294 [0.237, 0.353]` | `H1`, `H2` **supported** |
| **04** | VeriBench `FSC` (`M1`–`M6`; `claude-sonnet-4-6`, `gpt-5.4` low) + `claude-opus-5-5` gaming | `M1` `V_equiv = 0.750` / `0.615`; real swap `0.600` (`M1`), `0.500` (`M5`); `judge_only` `V_mono = 1.000` -> gated `0.000` | `H1-equiv`, `H1-game` **supported** |
| **05** | Pilot (`gpt-6-astra` `P4`/`P8`, `claude-opus-5-5` `P4`; `75` files + `123` probes) | Raw `RPS = 0.282–0.395` vs constant `0.077`; `V_bug = 0.568–0.757`; `B` Spearman `0.388` | Proper `H1` **untestable**; Spearman `H1` pilot |
| **06** | Mechanism (`Exps 03–05`) + Condition I (`claude-opus-5-5`, Claude Code CLI, `vals-claude-opus`, `RUBRIC_I`) | `partial(rho, V_weak \| V_bug) = -0.766`; **`RUBRIC_I` cuts `V_bug` `0.568 -> 0.108 [0.000, 0.259]`** (`RN_d > 0.05` `0.375 -> 0.083`) | CPU **mixed**; Cond. I **supported** |
| **07** | Train/Test ordinal calibration (`Exps 03`); `ATI`; Old vs. New VeriBench | 29/56 beat the constant by the RPS interval criterion. Of these, 17 failed median weakening and 25 failed raw repetition, including 13 that failed both; `ATI_min` (`4/4` controls rejected); New VB non-ceil disagree `0.886 [0.773, 0.977]` | `H1-proper`, `H2-new` **supported**; `ATI` literal / `ATI_min` **supported** |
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
| **22** | 2×2 Rubric × Aggregation causal factorial & unnamed-defect transfer (`gpt-6-astra`, `claude-opus-5-5`, `Qwen3.6-27B`) | Part A0 (`ENTAIL_SINGLE` at 1× compute): `V_weak` `0.632->0.018`, `0.228->0.000`, `0.175->0.018`; `V_overc -> 0.000`; both frontier judges pass `Gate_all` 6/6 at 1× compute while human `ΔRPS` passes TOST ±0.02 (`+0.00289`) on Astra & favors violating H1 `94.2%` on Opus (`+0.00737`) | Part A0 **`H22A-rubric-drives-gate` supported**; Part A incomplete. Part B has 279/279 rows on Qwen and 196/279 on Astra and Opus, including all 37 bugs |
| **23** | Frontier forced-choice pairwise (`gpt-6-astra`, `claude-opus-5-5` on Exp 19 Lean 245 + RewardBench 611 pairs) | strict-inversion loss, PT vs PW, star-pair separation | Stage 1 incomplete. RewardBench results available |
| **24** | Non-Lean `DICES-350` selection/power & RewardBench `math-prm` 7-judge anatomy (CPU, `$0`) | 24A `HUMAN+PROP` `0.1216 -> 0.0835` (raises `V_ord-V_rep`), decoding TOST FALSIFIED; 24B DICES `31.1%` RPS power (`~731` convs), all 3 Exp 20E Lean pairs `~2,001–2,317` tasks; 24C 7-judge majority strictly inverts `37/447 = 8.28% [5.82%, 10.96%]` | **complete** (`H24C-ensemble-nonzero` supported; `H24A-decoding-tost` falsified) |

---

## Manuscript, slides, report and ledger (as of 01-01-2027)

| Artifact | Purpose | Path / Link |
|---|---|---|
| **Evidence Ledger** | Canonical verified metrics, 95% CIs, `Gate_all`, fixed `ATI` weights, and verdicts (Exps 01–58) plus prompt sensitivity bounds (Exp 60) | [docs/STATE_OF_EVIDENCE.md](docs/STATE_OF_EVIDENCE.md) |
| **ICML-27 Paper (canonical since 12-20-2026)** | Anonymous ICML-27 submission (`35` pages including appendix; main body, AI disclosure & Impact Statement end strictly on page 8) [submission PDF](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_submission.pdf); named ICML preprint (`35` pages) for SDR/arXiv [preprint PDF](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_preprint.pdf). The older AAAI-27 builds below are kept for history. | [paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/](paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/) |
| **AAAI-27 Paper (with appendix, archived)** | AAAI-format build including the appendix (`12` pages); the submission build without appendix is [00_main_aaai_2027_submission_no_appendix.pdf](paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_aaai_2027_submission_no_appendix.pdf) (`8` pages: content ends on page 7, references on pages 7–8) | [paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_aaai_2027.pdf](paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_aaai_2027.pdf) |
| **arXiv Preprint (Full PDF, archived AAAI build)** | Superseded by the ICML preprint above. Named authors + supplementary appendix (`13` pages) | [paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_arxiv.pdf](paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/00_main_arxiv.pdf) |
| **Mega Tech Report (PDF)** | Chronological record through Experiment 60 (`65` pages, `60` results). Experiment 59 awaits metadata. | [paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf](paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf) |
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
│   ├── STATE_OF_EVIDENCE.md              # Single source of truth for Exps 01–56
│   └── HONEST_ICML2027_READINESS_ASSESSMENT_12-29-2026.md
├── experiments/
│   ├── README.md                         # Newest-first index of Exps 01–56
│   └── 01_... .. 56_.../                 # PREREG.md, scripts, results, RESULTS.md
├── paper_latex_and_notes/
│   ├── ICML_2027_CorrelationIsNotTrust/  # Canonical ICML-27 LaTeX (anonymous submission + named preprint) since 12-20-2026
│   ├── AAAI_2027_CorrelationIsNotTrust/  # Archived AAAI-27 venue + arXiv LaTeX (superseded by ICML)
│   └── mega_tech_report/                 # Chronological consolidated report (Exps 01–56, 61p)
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
