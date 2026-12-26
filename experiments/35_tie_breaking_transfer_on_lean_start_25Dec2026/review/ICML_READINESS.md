# ICML 2027 readiness and review record (12-25-2026)

**Hold submission.** The evidence supports a paper about how scoring and decisions diverge. The new decision policy cannot carry a general claim about choosing answers. The present results are short of an award case. The main risk is scientific even with better writing.

[Reviewed revision](https://github.com/brando90/correlation-is-not-trust/commit/ec2beabaf0d5bb346818e6a5f19bbb827600e33d) · [Matched decisions](../../34_matched_decision_loss_and_judge_selection_start_25Dec2026/RESULTS.md) · [Transfer](../RESULTS.md) · [Dated tables](https://docs.google.com/document/d/1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w/edit)

## Independent assessments

Four reviewers used separate clean copies of the same revision and the same question. Each was asked to reconstruct results, challenge them with counterexamples, distinguish analysis defects from venue risks and identify a decisive test. Votes refer to landing the retrospective changes at that revision. They are neither conference reviews nor votes on the subsequent edits.

| Reviewer | Assessment | Evidence that affected the revision |
|---|---|---|
| Codex Vals, GPT-6.3 Astra, ultra | Merge the analyses. Weak reject for ICML. | Reconstructed 51 input digests and task intervals. Identified exact-reference matching, the equal expected loss of one random order, the natural counterexample and missing probes in Experiment 22B. |
| Claude Fable 5.1, max requested | Do not merge. Borderline main track. | Reproduced three outputs and four tests. Identified the maximum score constraint, decoding differences, previously known baselines and outdated documentation. |
| Gemini Neon, extra-high requested | Do not merge. Borderline to weak reject. | Identified the adverse natural comparison, declaration renaming, missingness, calibration asymmetry and instability of judge selection. |
| Grok 4.7 via Cursor, extra-high requested | Do not merge. Not ready. | Reconstructed both studies. Flagged mixed decoding protocols, missing matched greedy comparisons, heterogeneous outcomes and incomplete selection evidence. |

All four reviews are in. **Three of four opposed landing the reviewed version.** After a quota refresh, the direct Grok CLI stopped at a model-settings check. Cursor delivered the missing Grok review. We verified the same clean revision and prompt digest in both runner records. Individual CLI effort settings were requested and are not all independently reported by the providers. The direct-main project records the work as provisional. Deterministic checks after editing do not change the reviewers' votes.

## Changes and evidence

- Reconstructed the exact-reference shortcut from Exp. 10 candidate and reference digests. All 24 identical controls match and no bug or statement defect matches. This solves all 169 choices with gold access. The comparison judge did not have identical access. The manuscript now reports that asymmetry and the natural counterexample.
- Recomputed strict errors for a renamed declaration without borrowing pairwise outputs from different texts. Documented single-order equivalence, call counts, different sampling temperatures, per-judge variability, dependence on fixed outputs and previously known baselines.
- Matched the full prompt manifest, bounded three missing individual orders, repeated selection without shared batches and used a common calibration sensitivity. Added the 83 missing rows per judge to a separate, tested input plan. No judgments were imputed.
- Corrected the preservation claim and described the absence of verifiable blinded controls in Experiment 32C. The adjudication JSON identifies no independent adjudicator. The primary analysis retains all original human labels.
- Rebuilt the two paper editions, corrected the scope of the formal argument and packaged offline score replay. The archive cannot recreate private prompts or independent judgments.

## Checks after the fourth report

In the three-judge subset with greedy decoding throughout, resolving ties reduced mean error by 0.1802 [0.1476, 0.2095] on bugs and 0.1705 [0.1514, 0.1905] on statement defects versus random tie breaking. This changes the panel and does not supply the three missing temperature-zero reruns. The manuscript now treats the six-judge replay as a mixed-protocol diagnostic and reports the greedy subset separately.

[Experiment 36](../../36_comparisons_without_a_gold_file_start_25Dec2026/RESULTS.md) takes away the supplied reference. All four vLLM judges used greedy decoding throughout. On 50 edited pairs comparing only ties reduced error by 5.00 points [2.75, 7.50] versus always comparing. On 87 natural pairs the reduction was 0.86 points [−1.87, 3.45]. These retrospective data still leave the fresh-task test open. The four reviewers did not evaluate this new analysis or the final rewrite.

## What would change the recommendation

[p 10/10] Compare two independently produced imperfect answers on fresh tasks with identical information for all methods. Use blinded independent labels and controls. Freeze the tie rule, random-order baseline, error loss and total cost before collection. Report errors preserved by strict scores as well as ties resolved. The policy can lose when the former exceed the pairwise errors avoided.

[p 9/10] Measure the benefit of selecting a judge on a task-disjoint evaluation, with uncertainty over both selection and evaluation. Existing splits frequently pick the same judge. The isolated sensitivity changes the picks and still supplies no reliable selection advantage.

[p 8/10] Close the documented omissions and collect within-rater repeats. The registered factorial, frontier Lean choices, five-judge panel and effort ablation remain partial. No extra paid inference or annotation was authorized or used.

The [ICML review criteria](https://icml.cc/Conferences/2027/ReviewerInstructions) make the distinct contribution important. [Landesberg](https://arxiv.org/abs/2603.12520) already addresses misleading aggregate scores for best-of-N decisions. [Liusie et al.](https://aclanthology.org/2024.eacl-long.8/) compare absolute and pairwise evaluation, including position and cost. The stronger contribution here would be a validated account of which mistakes a decision policy prevents and which it preserves.
