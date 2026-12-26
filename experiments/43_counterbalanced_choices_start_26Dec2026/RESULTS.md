# Qwen still chose B when the lists ended in A (12-26-2026)

**Status as of 12-26-2026 01:26 CST. Complete.** On 48 previously unused HelpSteer2-Preference prompts, Qwen3.5 9B Q4_K_M via Ollama 0.40.8 chose B in 330/384 comparisons (85.94%, 95% interval [78.65, 92.19]). This clears the registered 50% threshold. Even when both the instruction and allowed-output list ended in A, Qwen chose B in 85/96 comparisons (88.54% [81.25, 94.79]). The rule “always choose the last named option” cannot explain these choices. The results do not identify a general preference across models, labels, prompts or decoding systems.

**The original policy gain did not recur.** Comparing only ties cost 4.17 percentage points more error than always comparing on this sample, with an interval of [−5.21, 13.54]. This includes both a benefit and harm. The point estimate changed direction relative to Experiment 37. Both the sample and comparison design changed.

[Registration](PREREG.md) and [schedule](results/manifest.json) in [267cbc3](https://github.com/brando90/correlation-is-not-trust/commit/267cbc336ad8bb6affa5cd5977068dd85698e0f5) before inference · [Numeric choices](results/panel.csv) · [All estimates](results/layout.json) · [Execution receipt](results/execution.json).

## What changed the answer?

We varied three things independently. The first column lists the JSON field names attached to the first and second displayed responses. The second gives the order in the instruction. The last two report B choices for each allowed-output order, with 95% prompt intervals.

| Fields | Instruction | Allowed A then B | Allowed B then A |
|---|---|---|---|
| A then B | A or B | 45/48, 93.75% [85.42, 100] | 45/48, 93.75% [85.42, 100] |
| A then B | B or A | 46/48, 95.83% [89.58, 100] | 46/48, 95.83% [89.58, 100] |
| B then A | A or B | 35/48, 72.92% [60.42, 85.42] | 35/48, 72.92% [60.42, 85.42] |
| B then A | B or A | 39/48, 81.25% [68.75, 91.67] | 39/48, 81.25% [68.75, 91.67] |

Each contrast below matches calls differing in only one factor. Four contrasts per prompt give 192 paired comparisons per factor. When fields swap, keeping the same letter changes which answer is selected. For the other two contrasts, switching letters changes the answer. An identical repeat separately measures ordinary variation under the original all-AB setting.

| Changed factor | B share, AB minus BA in points | Answer changes | Prompts with any change |
|---|---|---|---|
| Field names | +17.71 [6.25, 29.17] | 150/192, 78.13% [66.67, 88.54] | 40/48, 83.33% [72.92, 93.75] |
| Instruction order | −5.21 [−10.42, −1.04] | 10/192, 5.21% [1.04, 10.42] | 5/48, 10.42% [2.08, 20.83] |
| Allowed-output order | 0 [0, 0] | 0/192 | 0/48 |
| Identical repeat | — | 0/48 | 0/48 |

With no repeat switches, the differences from the repeat rate equal the change rates shown. For each zero-event result the two-sided exact upper bound on any change per independent prompt is 7.40%. A bootstrap on all zeroes cannot measure that uncertainty. The experiment varied the schema submitted to Ollama. It does not establish whether the server preserved the order internally.

## Decisions against the published preferences

The human target is the published aggregate preference. A per-prompt unweighted vote majority agreed with that direction for all 48 prompts (162 individual votes). We kept both response texts in the same displayed positions throughout each prompt and alternated which response was first across the hash-sorted sample. We average the eight comparison losses per prompt, equivalent in expectation to a single uniform choice of layout. Calls below are for deploying the policy from scratch on 48 prompts. They exclude the extra measurements needed to audit it.

| Policy | Expected errors out of 48 | Error, % [95% interval] | Calls | Compare ties minus this policy, points |
|---|---:|---|---:|---|
| Compare only score ties | 22.75 | 47.40 [35.94, 58.85] | 119 | — |
| Always compare | 20.75 | 43.23 [36.98, 48.96] | 48 | +4.17 [−5.21, 13.54] |
| Scores with random tie breaking | 24.50 | 51.04 [40.63, 60.42] | 96 | −3.65 [−8.33, 0.52] |
| Choose the longer tied answer | 20.00 | 41.67 [27.08, 56.25] | 96 | +5.73 [−4.17, 15.10] |
| Always choose by length | 18.00 | 37.50 [25.00, 52.08] | 0 | +9.90 [−8.33, 27.60] |

Scores tied on 23/48 prompts (47.92% [33.33, 62.50]). Qwen gave the highest score on 51/96 items (53.13% [41.67, 64.58]) and on both items in 17/23 ties (73.91% [54.55, 90.91]). Comparing those 23 ties gave 9.75 expected errors, versus 11.5 under random tie breaking. On the 25 strict pairs the policy retained 13 errors but avoided only 11 expected comparison errors. Those two excess errors explain the entire difference of 4.17 points. In Experiment 37 the corresponding balance was 15 errors retained versus 43 avoided.

## Scope and verification

Experiments 37 and 42 and their three review reports informed this follow-up. No answers or prompts were reused. This is a new sample from the same public source using the same quantized model. All intervals except the stated exact bounds use 10,000 bootstrap draws of 48 whole prompts. The B share is the single primary outcome. Other intervals are marginal and descriptive. The policy differences are imprecise. No comparison establishes superiority or equivalence.

| Phase | Outcome |
|---|---|
| Reconstruct prompts independently from three pinned public files | All 528 request hashes and their order matched |
| Collect on the same Apple GPU at temperature zero | 528/528 valid in 530 attempts. Requests 1 and 29 timed out once and succeeded on retry. No extra spend. |
| Verify answer identity and bootstrap by an independent mapping | 48/48 prompts, 384 factorial comparisons, 48 identical repeats, 96 single scores |
| Timing | 00:10 to 01:26 CST, within two hours. No continuation used. |

From the numerical panel, run `python3 scripts/layout43.py` and `python3 -m pytest -q scripts/test_layout43.py`. The independent input tests need the three original files in HS2_DIR. These checks test the transformation from labels to answers, retained errors, sign of differences and interval calculation. Raw prompts and per-call logs stay off GitHub. NVIDIA HelpSteer2 and HelpSteer2-Preference data are used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Source version](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a).

**TLDR-end:** [correlation-is-not-trust: counterbalanced choices] The B preference persisted. Comparing ties did not show a clear decision advantage on the new prompts.
