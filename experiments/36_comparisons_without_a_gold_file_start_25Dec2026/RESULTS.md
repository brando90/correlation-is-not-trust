# Deciding when to compare answers without a gold file (12-25-2026)

As of 12-25-2026. **Comparing only ties helped on deliberately edited answers. On natural answers the estimate was inconclusive.** Four fixed judge LLMs used vLLM at temperature zero with single-response scores and a structured two-order comparison. Neither prompt supplied a gold answer.

[Registration](PREREG.md) committed as [ab636b3](https://github.com/brando90/correlation-is-not-trust/commit/ab636b390d6d7673c7f44c0b9cc45d29b8be48a9) before calculating this contrast. This retrospective analysis uses existing Experiment 33 judgments. Individual natural-pair results and edited-pair marginal results were already known. No new annotations or inference. The four independent reviews of an earlier manuscript did not cover this follow-up.

## What changed

With strict score preferences, this rule retains pointwise errors while avoiding any errors the pairwise comparison would have made. With tied scores, the two rules coincide. In 200 decisions on the primary sample, retaining strict scores cost one error and avoided 11 expected errors. In 348 decisions on the natural sample, it cost 39 and avoided 42. The composition of the samples and the labels differ. These data do not identify a causal effect of editing.

An error costs one, a score tie or order disagreement costs half, and a correct decision costs zero. Lower is better. Excess is ties only minus always. The primary criterion was an upper endpoint below +0.0100 on the 50 edited pairs rated at least 3/4 before editing. It was met. On the natural sample the interval includes both no effect and more than one percentage point of harm.

| Sample | Prompts | Scores | Always | Ties only | Excess [95% interval] | Tied decisions |
|---|---:|---:|---:|---:|---|---:|
| Edited, rating 3–4 | 50 | 0.27250 | 0.26500 | 0.21500 | -0.05000 [-0.07500, -0.02750] | 107/200 |
| Same, one disputed edit excluded | 49 | 0.26786 | 0.26020 | 0.20918 | -0.05102 [-0.07653, -0.02806] | 103/196 |
| All edited | 100 | 0.29125 | 0.26250 | 0.22125 | -0.04125 [-0.06000, -0.02250] | 223/400 |
| All except disputed edit | 99 | 0.28914 | 0.26010 | 0.21843 | -0.04167 [-0.06061, -0.02273] | 219/396 |
| Edited, rating 4 | 25 | 0.24000 | 0.22000 | 0.18500 | -0.03500 [-0.07000, -0.00500] | 46/100 |
| Natural, rating gap at least 3 | 87 | 0.32328 | 0.29310 | 0.28448 | -0.00862 [-0.03448, +0.01868] | 147/348 |

The edited benchmark assumes the original is superior. Humans rated only the original. Experiment 30 identified one edit (hs2_01054) that could correct an error. We retain it in the registered test and exclude it in the two post hoc checks above. All 87 natural labels are retained.

## The four vLLM judges

| Judge | Edited excess, 50 prompts [95% interval] | Natural excess, 87 prompts [95% interval] | Strict errors kept, edited | Strict errors kept, natural |
|---|---|---|---:|---:|
| Gemma 3 27B | -0.04000 [-0.08000, -0.01000] | -0.04023 [-0.09195, +0.01724] | 0 | 5 |
| Llama 3.1 8B | -0.04000 [-0.08000, -0.01000] | -0.02874 [-0.05747, -0.00575] | 0 | 4 |
| Mistral 7B v0.3 | -0.07000 [-0.13000, -0.02000] | +0.04598 [-0.02299, +0.11494] | 1 | 19 |
| Qwen2.5 7B | -0.05000 [-0.09025, -0.01000] | -0.01149 [-0.06897, +0.04598] | 0 | 11 |

Intervals are marginal paired percentile intervals from 10,000 draws over prompts with seed 20261225, jointly across the four judges. They condition on the selected prompts, fixed judges and observed outputs. The primary sample has 50 distinct prompts. Four ratings of each do not create 200 independent prompts. Secondary estimates are descriptive.

## What the comparison costs

On the primary panel, comparing all 200 pairs once in a uniformly random order costs 200 calls. With scores already available, comparing only ties once costs 107 additional calls. Starting from scratch requires 400 scoring calls plus 107 comparisons, or 507 calls. Running both orders to diagnose instability raises the total to 614. A uniformly sampled order has the same expected loss as the two-order mean. There is no demonstrated end-to-end cost saving over direct comparison.

With the same comparison budget per judge and scores available, uniformly allocating the extra calls instead of targeting ties raises mean loss by 0.05570 [0.03775, 0.07180] on the edited primary sample and 0.02405 [0.00428, 0.04337] on natural pairs. This baseline uses its expectation, recomputing each judge's tie fraction in every bootstrap draw. The calculation excludes token costs, retries and latency.

## Reproduction

Run `python3 scripts/compare.py` and `python3 -m pytest -q scripts/test_compare.py` from this directory. The tests verify all 16 input digests and independently reconstruct each decision from the logged orders. [Numerical results](results/comparison.json) · [Offline replay](../../paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/matched_replay.zip) · [Dated Google Doc](https://docs.google.com/document/d/1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w/edit)
