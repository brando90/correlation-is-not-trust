# ICML 2027 readiness review (12-26-2026)

**Hold submission.** My assessment is weak reject. I see a useful audit of how ratings become decisions, with enough evidence for several specific empirical conclusions. I do not see an award case. The most convincing result is a mismatch on the same examples. Two small judges can improve on a constant rating forecast while often choosing a different answer after only the labels change. The best practical comparison rule remains unclear.

## What was reviewed

The three independent reports examined [revision d89a8b0](https://github.com/brando90/correlation-is-not-trust/commit/d89a8b045818def5550e62fb2d56e427905e6bac) including Experiments 44–49. They used the same request to find counterexamples, reconstruct at least one estimate independently, separate implementation defects from scientific limitations and assess the contribution. The frozen files were read-only. The reviews preceded the repairs and Experiments 50 and 51. These later changes have deterministic checks, with no new reviewer endorsements.

| Review client and requested model | Independent reconstruction | Verdict on reviewed draft |
|---|---|---|
| Vals Codex CLI 0.180.0, codexd-vals, gpt-6.3-astra ultra | 938 versus 866 expected errors out of 2,400 dialogue decisions. Combined choices can still reverse under relabeling. Found the raw versus aggregate mismatch on Lean. | DO-NOT-MERGE. Weak reject. No award case. |
| Gemini CLI 1.6.4, gemini-4-neon-xhigh | Recomputed vote counts, linked-annotation concerns, numerical repeats and the alternative allocation baseline. Ran the numerical supplement. | DO-NOT-MERGE. Weak reject. No award case. |
| Cursor CLI 2026.12.23-045d656, Grok 4.7 xhigh | Reconstructed the three-family switch counts, preference losses and 8,206-prompt vote contrast. Identified near-constant modal ratings. | DO-NOT-MERGE. Hold. No award case. |

Three of four reviewers reported. The existing Claude hold prevented the fourth review. The full high-QA requirement remains unmet. Models and efforts describe client settings. Provider-side routing is unverified. The unanimous objection applies to the reviewed revision. The votes do not constitute a probability of acceptance.

## Which objections survived independent checks

| Finding | Evidence and disposition |
|---|---|
| Raw repetitions and medians answer different questions | Confirmed. Of 29/56 configurations whose matched RPS interval favored the judge, 17 failed on median weakening and 25 on raw repeats, including 13 failing both. Only 12 failed solely on raw repetition. All 550 weakening failures in 1,650 comparisons were ties by the archived tolerance. Independently recomputed median repeatability is unknown. Replaced the combined plot with a contingency table and corrected the abstract and thresholds. [Public reconstruction](../../07_proper_scores_are_not_trust_and_amortized_property_certification/results/retrospective.json). |
| Resolving order does not resolve labels | Confirmed. In Experiment 44, the two-order rule gave strictly opposite answers on 293/1,200 label exchanges, 24.42% [21.75, 27.17]. On the Qwen example at line 109 of the label table the sign reversed even though both text orders agreed for each naming convention. The initial dialogue design lacks the fourth comparison needed to measure this. [Replay](../results/posthoc48.json). |
| Margin magnitudes may be unnecessary | On 800 dialogues, keeping unanimous votes and taking the longer reply on a split gave 35.65% error. The margin rule had 0.44 points more error [−1.48, 2.38]. Two expected ratings gave 35.58% and require all five digit logits. Modal ratings with random ties gave 41.29%. The margin improvement over one call does not establish an advantage under a two-call budget. [Prospective test on unused dialogues](../../50_crossed_dialogue_choices_start_26Dec2026/PREREG.md). |
| Raw label sensitivity may depend on implementation | All 31 restricted repeat changes occurred with different batch sizes. Holding both dimensions fixed still left switches on 148/392, 226/367 and 246/405 comparisons in Experiment 44. We cannot identify the cause of the numerical variation from saved outputs. Changing field order in Experiment 48 also changes alignment with the instructions. [Diagnostics](../../45_matched_comparison_budgets_start_26Dec2026/results/batch_checks.json). |
| Forecast gains could coexist with low resolution | Confirmed. Phi gave 379/400 replies a three. Its two modal ratings tied 182/200 times. Only 251/1,600 generated verdicts were readable. All seven observed disagreements were in one direction. They do not establish a tokenization effect on the missing cases. We retained the failed answer-prefix test, explicitly limited to its one-letter parser. [Generation](../../47_generated_verdicts_start_26Dec2026/RESULTS.md) and [prefix](../../49_verdict_prefix_start_26Dec2026/RESULTS.md). |
| Tie allocation looks stronger against length | Confirmed as a point estimate. The four-judge gain over uniformly allocating comparisons fell from 5.84 points to 3.64 [1.99, 5.23] when other ties were broken randomly. The change of 2.20 [−0.46, 4.68] is uncertain. The registered joint criterion remains inconclusive. [Controls](../../45_matched_comparison_budgets_start_26Dec2026/RESULTS.md). |
| Omitted votes may remain represented by their own ratings | The [source](https://arxiv.org/html/2410.01257v2#S2) confirms shared collection. Holding out the vote does not ensure that the rating aggregate excludes that voter. Vote counts alone cannot reveal the retained identities, particularly under [adaptive recruitment](https://arxiv.org/html/2406.08673v1#S2.SS1). The main text now uses [conditional removal bounds](../../51_rater_removal_bounds_start_26Dec2026/RESULTS.md). On the equal-count subset either sign is possible. |
| Reporting defects | Named the harness and restricted readout, disclosed the near-constant scores, corrected the bootstrap range, cross-reference and table rounding. Removed the assertion that all four judges individually benefited. Retained the project title. The text distinguishes ties from strict errors. |

The additional diagnostic intervals above are marginal and post hoc. The rater-removal calculation has a separate preregistration. Four fixed judges, their prompts and repeated layouts are not independent draws from a population of deployed systems.

## Tests after the three reviews (12-26-2026)

The findings below come from subsequent work and have not received reviewer votes.

- [Experiment 50](../../50_crossed_dialogue_choices_start_26Dec2026/RESULTS.md) extended the test to Qwen2.5 7B and the next 800 dialogues. Greedy output was readable in 7,200/7,200 comparisons. The switch excess was 20.78 points [18.34, 23.22]. A one-letter generation failure cannot explain this observation. With the same two-call budget, using agreement and length had 0.86 points less error than summing margins [−3.20, 1.42 for fallback minus margin]. This interval does not establish which rule works better. Combining orders left 131 strict changes and 18 indeterminate cases out of 1,600.
- The separate rater analysis permits both signs of the comparison under a shared-rater assumption. The [masked review pilot](../../38_independent_preference_check_start_25Dec2026/BLIND_PILOT.md) supplies blank forms only. The four repeats per person are too few for precise repeatability estimates.
- [Experiment 22B](../../22_rubric_vs_aggregation_2x2_and_unnamed_defect_transfer_start_23Dec2026/results.md) now has all 279 planned rows on Qwen3.6-27B. Changes after 26/45 reversals exceeded 20/45 repeats by 13.33 points [−2.22, 28.89]. The runtime changed. The two-model gate remains open.

## Why the verdict remains a hold

[Landesberg](https://arxiv.org/abs/2603.12520) already studies selection failures hidden by scores. [Liusie et al.](https://aclanthology.org/2024.eacl-long.8/) study comparisons and presentation. [Villuri et al.](https://arxiv.org/abs/2610.00054) examine first-token versus generated choices. The useful contribution here is the matched measurement of forecasting, decisions, changes under relabeling, abstention, cost and partial identification. The paper cannot claim discovery of positional bias or a generally better two-call algorithm.

A stronger case would require reliable generated decisions from several strong judges on untouched pairs and independent factual adjudication with rater IDs. Those data would distinguish correct choices from agreement with a linked annotation process. To challenge the current story, test whether judges beating both constant and length-based rating forecasts show little excess switching under a generated readout and whether the matched alternatives erase any margin advantage. Keep all incomplete and contrary results visible.

[ICML submission draft](../../../paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/00_main_icml_2027_submission.pdf) · [Evidence ledger](../../../docs/STATE_OF_EVIDENCE.md) · [Earlier review](../../37_fresh_human_preferences_start_25Dec2026/review/ICML_READINESS.md)
