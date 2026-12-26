# Order stability when a judge can abstain (12-25-2026)

As of 12-25-2026. Retrospective replay. We know the previous zero score-change rates and 65% and 59% joint coverage. We have seen the schema and univariate counts. We have not computed changes in acceptance.

## Hypothesis and falsifier

Reporting zero score changes on the intersection of accepted sets can conceal changes in whether the judge answers. One change of acceptance between first and reordered presentations falsifies exact output invariance on that sample. If there are none, report that fact. Neither outcome establishes a causal effect of reordering. Compare to an unchanged-presentation repeat as the primary noise control wherever available. A paired 95% interval above zero for order minus repeat supports excess instability on that domain. Below zero contradicts excess. Otherwise call it inconclusive. No pooled test across domains.

## Model, data and methods

Use the saved GPT-6 Astra (Codex) and Claude Opus 5.5 (Claude Code) scores on DICES-350 (Experiment 13) and HelpSteer2 correctness (Experiment 27). Use all jointly observed original and order probes, expecting 100 items per domain. On each presentation independently emit the common score if the two judges agree, else abstain. Report separate coverage, joint coverage, transitions to and from abstention, score changes among accepted pairs, any output change among all pairs, and answer loss or change conditional on initially answering. Compare to the mean of the two judges without abstention and each single judge. Include initially unanswered examples. Show a counterexample using only public numerical fields if available.

Use the intersection with the same-item exact repeats for the order-minus-repeat contrast. Explicitly check whether batch companions and displayed positions match the intended repeat and reversal. Resample original batches as units for each domain, with all outcomes on a given item kept together. Use 10,000 paired cluster draws, seed 2026122541, marginal 95% percentiles. Include the number of valid draws. Exact binomial intervals on any all-zero score-change rate are descriptive under item independence. Report limits from shared batches, deterministic replay and multiple domains. No new inference. One local CPU process, five minutes, zero charges.
