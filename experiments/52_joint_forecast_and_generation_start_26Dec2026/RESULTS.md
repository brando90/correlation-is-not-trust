# A gain over the constant and unstable generated choices (12-26-2026)

**The joint prediction remains unresolved.** On the same 200 HelpSteer2 prompts, Qwen2.5-7B-Instruct forecast human helpfulness ratings better than a constant and changed its generated choice on 223/800 label exchanges versus 1/200 repeats. The gain over a length-only rating forecast did not clear the simultaneous threshold. This matters because a constant baseline cannot tell whether a judge has learned more than a simple cue.

[Registration at 73e24d8](https://github.com/brando90/correlation-is-not-trust/commit/73e24d8ec5d1fa428e68c878b0983b7ec5da13cf) · [Results](results/analysis52.json) · [Independent reproduction](results/verification52.json) · [Exploratory check](EXPLORATORY.md) · [Figure](results/matched_generation.png)

## Three registered comparisons

| Contrast | Estimate | Simultaneous 95% interval | Required lower endpoint | Verdict |
|---|---:|---:|---:|---|
| Constant RPS minus judge RPS | +0.0230 | [0.0028, 0.0425] | >0 | Supported |
| Length RPS minus judge RPS | +0.0162 | [−0.0023, 0.0332] | >0 | Unresolved |
| Generated label switches minus repeats, percentage points | +27.38 | [22.88, 32.00] | >10 | Supported |

The preregistration requires all three lower bounds to clear their cutoffs. The interval for the length contrast includes zero and improvements of practical interest. It cannot establish equivalence. We used 20,000 resamples of whole test prompts with fitted forecasts held fixed and both tails at 0.025/3. The judge saw the same 400 test responses for both tasks. Each prompt received equal weight.

Ranked probability score (RPS, lower is better) averaged the squared cumulative probability errors across three thresholds. The empirical rating distribution gave 0.2143 [0.2008, 0.2279]. Ordinal forecasts using character count or the judge's modal digit gave 0.2075 [0.1955, 0.2203] and 0.1913 [0.1745, 0.2093]. All three fits used 64 development prompts. These and all following intervals are marginal 95% intervals.

The unadjusted gain over length was 0.0162 [0.0012, 0.0305]. Separately resampling development and test prompts with refitting in 1,000 draws gave intervals of [0.0058, 0.0395] over the constant and [0.0004, 0.0309] over length. The marginal intervals do not replace the registered simultaneous test.

## Changes in the selected answer

All 1,800 generated verdicts were readable and agreed with the restricted first-step choice from the same call. The identical repeat measures computational reproducibility under a different batch. Each layout changes one specified feature of the prompt. When the field names switch, the same letter refers to the other response.

| Change | Winner changes | Percent [95% interval] |
|---|---:|---:|
| Identical repeat | 1/200 | 0.50 [0.00, 1.50] |
| Exchange field names | 223/800 | 27.88 [24.13, 31.75] |
| Move answer texts | 431/800 | 53.88 [49.00, 58.75] |
| Reverse letters in the instruction | 85/800 | 10.63 [8.38, 13.00] |

The four exchanges for each prompt share answers. We kept their dependence in resampling. None of these counts establishes factual correctness.

## Exploratory check on pairs with stronger human agreement

We specified this [additional analysis](EXPLORATORY.md) during collection at [b317d2d](https://github.com/brando90/correlation-is-not-trust/commit/b317d2d04f1be9f4033bf4e8dc77fc8f36f2e087), before reading the new predictions. Earlier models and the human labels were known. All voters chose the response with a helpfulness score at least two points higher on 63 prompts.

| Group | Label switches | Repeats | Excess, points [95% interval] | Preference errors [95% interval] |
|---|---:|---:|---:|---:|
| Strong agreement | 65/252 | 0/63 | 25.79 [19.44, 32.54] | 119/504, 23.61% [18.06, 29.37] |
| Other pairs | 158/548 | 1/137 | 28.10 [23.72, 32.66] | 442/1,096, 40.33% [36.41, 44.16] |

The excess difference between groups was −2.31 points [−10.17, 5.71] with 20,000 stratified prompt resamples. Zero of 63 repeats still permits a 5.69% exact upper limit under independent prompts. The observed switches extend to pairs with strong agreement. These groups cannot establish a causal role for difficulty or equal rates between groups. The ratings and votes can share contributors. See the [stratified results](results/agreement52.json).

## Descriptive decision errors

| Policy | Error in percent [95% interval] | Calls over 200 decisions | Expected input tokens |
|---|---:|---:|---:|
| Longer answer | 42.00 [35.00, 49.00] | 0 | 0 |
| One comparison | 35.06 [31.63, 38.50] | 200 | 145,060 |
| Two modal ratings | 38.50 [34.25, 42.75] | 400 | 207,074 |
| Two expected ratings | 33.50 [27.00, 40.00] | 400 | 207,074 |
| Sum of oriented margins | 29.00 [23.63, 34.63] | 400 | 290,120 |
| Agreement with length fallback | 32.00 [26.38, 37.88] | 400 | 290,120 |

Two-order margins reduced preference error by 6.06 points [2.38, 9.69] over one comparison. The gains over expected ratings and agreement with a length fallback were 4.50 [−1.19, 10.19] and 3.00 [−1.75, 7.75] points. The summed decisions still switched strictly on 51/400 field exchanges, with another six indeterminate cases. The two modal ratings tied on 112/200 prompts. These descriptive comparisons do not alter [Experiment 50](../50_crossed_dialogue_choices_start_26Dec2026/RESULTS.md).

## Provenance and limitations

Transformers 4.55.4, PyTorch 2.7.0+cu126, bfloat16, SDPA, native chat template, one RTX A4000. All 2,328 requests succeeded on the first attempt in 647 seconds with 1,580,632 input tokens, 3,600 comparison output tokens including termination and 528 discarded rating tokens. No additional charges. The [run metadata](results/qwen.meta.json) and [log](results/qwen.jsonl) contain no response text. All input token hashes match the previous Qwen2.5 3B panel. The second implementation used a different optimizer and threshold parametrization. Its largest difference across the rating estimates and primary interval endpoints was below 0.000000065. Generated estimates matched exactly.

The 7B model was selected after seeing readable generation on Helpful Base. These are known prompts from the [earlier sample](../44_multifamily_replication_start_26Dec2026/RESULTS.md), filtered by rating range and directional preference. The results cannot identify an effect of model size or establish generality across stronger model families. They do not test memorization or independent factual judgments.
