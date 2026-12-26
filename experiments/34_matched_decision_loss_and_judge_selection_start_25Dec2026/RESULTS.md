# When a second comparison helps (12-25-2026)

As of 12-25-2026. On Lean, the executable-body comparison reduced decision loss on the same pairs. On natural HelpSteer2 responses no judge had a clear advantage from the checklist. The matched data do not establish preservation of rating accuracy across all six judges.

[Protocol](PREREG.md) frozen in 944f06d after earlier aggregate results were known. The analysis uses existing calls. No new annotations or model runs. All intervals are marginal 95% percentile intervals from 10,000 paired draws over tasks for Lean and prompts for HelpSteer2, seed 20261225. Comparisons condition on stored batches, sampled outputs, selected models and training calibrations. No null tests were run.

## Matched decision loss

A wrong decision costs one. A pointwise tie or disagreement between presentation orders costs half. Under this rule choosing the first position always costs half even with zero two-order inversions. Positive differences favor the check. Bounds assign extreme outcomes to missing comparisons over all planned pairs. They describe missing data only.

### Lean implementations, entailment scores versus a dedicated comparison

| Judge | Harness | Pairs | Clusters | Baseline | Check | Reduction [95% interval] | Full bounds |
|---|---|---:|---:|---:|---:|---|---|
| GPT-6 Astra | Codex | 34/37 | 11 | 0.3824 | 0.0441 | 0.3382 [0.1364, 0.4643] | 0.2297 to 0.3108 |
| Claude Opus 5.5 | Claude Code | 37/37 | 11 | 0.3378 | 0.0541 | 0.2838 [0.0526, 0.4512] | 0.2838 to 0.2838 |

### Natural HelpSteer2, ordinary versus structured comparison

| Judge | Harness | Pairs | Clusters | Baseline | Check | Reduction [95% interval] | Full bounds |
|---|---|---:|---:|---:|---:|---|---|
| GPT-6 Astra | Codex | 87/87 | 87 | 0.1954 | 0.1839 | 0.0115 [-0.0460, 0.0747] | 0.0115 to 0.0115 |
| Gemma 3 27B | vLLM | 87/87 | 87 | 0.2414 | 0.2299 | 0.0115 [-0.0460, 0.0747] | 0.0115 to 0.0115 |
| Llama 3.1 8B | vLLM | 87/87 | 87 | 0.2586 | 0.2931 | -0.0345 [-0.1034, 0.0345] | -0.0345 to -0.0345 |
| Mistral 7B v0.3 | vLLM | 87/87 | 87 | 0.3966 | 0.3793 | 0.0172 [-0.0345, 0.0690] | 0.0172 to 0.0172 |
| Claude Opus 5.5 | Claude Code | 86/87 | 86 | 0.1570 | 0.1221 | 0.0349 [-0.0174, 0.0872] | 0.0230 to 0.0460 |
| Qwen2.5 7B | vLLM | 87/87 | 87 | 0.2586 | 0.2701 | -0.0115 [-0.0690, 0.0460] | -0.0115 to -0.0115 |

### Sensitivity excluding eight disputed or ambiguous labels

| Judge | Harness | Pairs | Clusters | Baseline | Check | Reduction [95% interval] | Full bounds |
|---|---|---:|---:|---:|---:|---|---|
| GPT-6 Astra | Codex | 79/79 | 79 | 0.1139 | 0.1139 | 0.0000 [-0.0570, 0.0633] | 0.0000 to 0.0000 |
| Gemma 3 27B | vLLM | 79/79 | 79 | 0.2215 | 0.2152 | 0.0063 [-0.0570, 0.0696] | 0.0063 to 0.0063 |
| Llama 3.1 8B | vLLM | 79/79 | 79 | 0.2468 | 0.2911 | -0.0443 [-0.1139, 0.0253] | -0.0443 to -0.0443 |
| Mistral 7B v0.3 | vLLM | 79/79 | 79 | 0.3987 | 0.3861 | 0.0127 [-0.0380, 0.0696] | 0.0127 to 0.0127 |
| Claude Opus 5.5 | Claude Code | 78/79 | 78 | 0.0705 | 0.0513 | 0.0192 [-0.0321, 0.0705] | 0.0063 to 0.0316 |
| Qwen2.5 7B | vLLM | 79/79 | 79 | 0.2342 | 0.2468 | -0.0127 [-0.0759, 0.0443] | -0.0127 to -0.0127 |

The Lean baseline tied on 26/34 Astra and 25/37 Opus comparisons with complete orders. Neither judge strictly preferred a bug pointwise. The verification prompt resolved all these ties, but introduced an error or flip on two previously correct comparisons for each judge. Omitting any single task leaves positive reductions for both. This is a joint change of task instructions, evidence and response format. It does not identify a checklist effect.

A policy that compares only ties incurred zero loss on these same discovery cases. It was chosen after looking at the outcomes. [Experiment 35](../35_tie_breaking_transfer_on_lean_start_25Dec2026/RESULTS.md) tests the fixed policy on other judges. [Routing diagnostics](results/routing.json) also compare isolated scores with ordinary and structured tie breaking on natural pairs. The discovery result is not a guarantee.

## Isolated minus batched ranked probability score

Smaller values favor isolation. Preservation requires the upper endpoint to be below +0.0100. The historical Experiment 33 decision used marginal point estimates. Removing batch mates makes their order inapplicable. Repeat reliability is a separate property. No inference about the quality of a final decision follows from keeping a separate score fixed.

| Set | Judge | Harness | Matched | Batched | Isolated | Change [95% interval] | Clears margin |
|---|---|---|---:|---:|---:|---|---|
| natural | GPT-6 Astra | Codex | 87/87 | 0.2075 | 0.2089 | 0.0013 [-0.0057, 0.0081] | Yes |
| natural | Gemma 3 27B | vLLM | 87/87 | 0.2191 | 0.2043 | -0.0148 [-0.0310, 0.0011] | Yes |
| natural | Llama 3.1 8B | vLLM | 87/87 | 0.2399 | 0.2330 | -0.0069 [-0.0213, 0.0067] | Yes |
| natural | Mistral 7B v0.3 | vLLM | 82/87 | 0.2502 | 0.2531 | 0.0030 [-0.0046, 0.0103] | No |
| natural | Claude Opus 5.5 | Claude Code | 78/87 | 0.1832 | 0.1934 | 0.0103 [0.0024, 0.0190] | No |
| natural | Qwen2.5 7B | vLLM | 87/87 | 0.2474 | 0.2282 | -0.0192 [-0.0320, -0.0064] | Yes |
| original | Gemma 3 27B | vLLM | 100/100 | 0.1690 | 0.1731 | 0.0041 [-0.0057, 0.0142] | No |
| original | Llama 3.1 8B | vLLM | 100/100 | 0.1792 | 0.1751 | -0.0041 [-0.0130, 0.0045] | Yes |
| original | Mistral 7B v0.3 | vLLM | 95/100 | 0.1846 | 0.1835 | -0.0011 [-0.0085, 0.0062] | Yes |
| original | Qwen2.5 7B | vLLM | 100/100 | 0.1698 | 0.1637 | -0.0061 [-0.0165, 0.0041] | Yes |

Natural pairs have a human correctness gap of at least three on a zero-to-four scale. Binary accuracy on unselected prompts is not measured. We matched both sides of the initial presentation. One Opus prompt is absent across all Opus files, so the denominator comes from the common manifest. For open weights, each condition uses its own training fit. For the two frontier judges both use the original training fit. The observed increase for Opus is above zero but its interval includes the margin.

## Selection on the common 73 prompts

Across 200 overlapping splits of 36 selection and 37 evaluation prompts, ranked probability score selected Opus 199 times, Spearman correlation 196, direct loss 198, and direct loss within 0.01 of the best score 199. Mean evaluation losses were 0.1504, 0.1532, 0.1516 and 0.1504 respectively. Each paired central 95% split range versus ranked probability score was [0, 0] because almost all choices coincided. These are split ranges, with rare disagreements outside them. This descriptive test cannot establish equivalence or resolve the original five-judge Experiment 31B. Batches may span the split.

## Reproduction

From this directory run `python3 scripts/analyze.py`, `python3 scripts/policy.py` and `python3 -m pytest -q scripts/test_analysis.py`. [Matched data](results/matched.json) include source digests, missing comparisons, strict and flip rates, coverage and selective risk, cross-entropy, total variation distance, Pearson, Spearman, Kendall, raw means, mean absolute error and signed bias. A single stored execution per condition cannot quantify run-to-run uncertainty. Human repeat ratings are unavailable here.
