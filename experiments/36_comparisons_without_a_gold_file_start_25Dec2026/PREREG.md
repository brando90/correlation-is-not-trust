# Comparing answers without a supplied gold file (12-25-2026)

As of 12-25-2026. Registered, retrospective, CPU only. The Lean ceiling and individual natural-pair routing results in Experiments 34–35 are known. Experiment 33 reported marginal scores and choices for edited answers. We freeze the joint analysis on edited pairs now. The natural panel is a descriptive comparator only.

## Hypothesis and decision rule

When the judge no longer sees a supplied gold answer, does keeping strict scores still preserve the performance of comparing every pair? The primary contrast is mean error of comparing only ties minus error of always comparing. Use original vs edited pairs with original human correctness at least 3. Require the upper 95% endpoint below +0.01 for preservation. An interval wholly above +0.01 supports material harm. Otherwise report inconclusive. The one percentage point tolerance is a practical choice for this analysis. We do not treat it as equivalent to a margin on a proper score.

## Protocol and models

Use Experiment 33 saved isolated zero-to-four scores and two-order structured choices for Gemma 3 27B, Llama 3.1 8B, Mistral 7B v0.3 and Qwen2.5 7B via vLLM, greedy. Match original test and CONTRADICT by item identifier. For natural prompts match the human-preferred response to its alternative by pair identifier. Assert the same labels and complete item universe within each panel. No pooling across panels. A defective edit is a benchmark assumption. People rated the original only.

Report all 100 edited items as sensitivity, separately restrict to original human correctness 4 and show all 87 natural pairs. Retain disputed labels. Do not select on model score, observed correctness of a decision or agreement. Report numbers of strict errors retained, order errors avoided and score ties. The primary inference is a paired percentile interval resampling prompts 10,000 times, seed 20261225, jointly across the four fixed judges. Weight judges and prompts equally. No tests on secondary outcomes or claims of new data.

## Baselines and costs

Score-only ties are random. A uniformly chosen comparison order has the same expected error as the two-order mean. Charge 0 for correct, half for a tie or flip and 1 for an error. On each strict score preference the excess is pointwise minus pairwise error. On ties it is zero. Compare against unconditional choice and the expectation when sampling exactly as many random pairs per judge as there are ties. Recompute the tie fraction each bootstrap draw. Include both stand-alone costs and incremental costs in calls. One input at a time, one attempt per valid prediction, no latency or token assumptions.

## Spend and stop

No new inference, spend, network, annotation or changes to previous experiments. Stop on any unmatched item, duplicate, invalid orientation or inconsistent label. Hash all numerical inputs and verify against an independent row-level reconstruction. Retain all findings, including contrary or inconclusive results.
