# Experiment 31B amendment to the JSON instructions (12-26-2026)

As of 12-26-2026, before any 31B open-weight judging. The original
[registration](PREREG.md) remains unchanged. This amendment concerns only the
JSON instructions for pointwise judgments on the 31A natural pairs in 31B.

## Information available before the amendment

Experiments 27, 30A and 31A had already reported their frontier judge results.
The natural pairs, labels, historical refusals and the 31A findings were
known. Both frontier judges showed tie-inclusive violations, and neither
showed a significant reduction in loss from pairwise judging on natural
pairs. The [31A audit](RESULTS.md) documented that the frontier runs used
a paraphrase with descending anchors, grouped the high responses before
the low responses and retained the pairwise numbers and polarity hint.
The disputed synthetic edit to `hs2_01054` in 30A was known. This amendment
does not retrospectively change those runs. The inputs are reused and the
amendment is prospective only for the three open-weight judges.

## Exact change

The original registration specifies the Experiment 27 rubric verbatim and
four items per 31A batch. Its literal example requires five scores. For
each 31B natural pointwise batch use the exact Experiment 27 rubric, including
its ascending 0–4 anchors. Change only the two spans below in its final line.

| Items present | JSON key range | Example |
| --- | --- | --- |
| 5 (original 27) | `("1".."5")` | `{"1": 4, "2": 2, "3": 3, "4": 1, "5": 4}` |
| 4 | `("1".."4")` | `{"1": 4, "2": 2, "3": 3, "4": 1}` |
| 2 | `("1".."2")` | `{"1": 4, "2": 2}` |

Apply this substitution to 43 batches of four and one final batch of two
in each of `NAT_R1` and `NAT_ORD`. Preserve the order of 87 high responses
followed by 87 low responses. Reverse the items within each batch for
`NAT_ORD`. No padding or rebalancing. The 43 of 44 batches with just one
side in each order retain the original risk of context effects. Experiments
27 and 30A and both orders of 31A pairwise prompts are unchanged. Keep the
disputed edit. Historical missing rows do not reduce the planned denominator.

## Scope of interpretation

All other registered terms remain in force, including the three Qwen
judge LLMs on SNAP skampere1 with greedy local vLLM, the 27-based replication
criterion and the descriptive 200-split comparison. The criterion uses
the unchanged Experiment 27 prompts. The 31B natural pointwise inputs
depart from literal verbatim reuse by the JSON edits above. They also
differ from the paraphrased rubric used by the two 31A frontier judges.
A comparison across all five therefore mixes rubric and judge differences
on these natural items. The amendment supplies no results or additional
decision rules.
