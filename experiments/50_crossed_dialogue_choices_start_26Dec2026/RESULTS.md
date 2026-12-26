# Relabeling changed one in five generated choices (12-26-2026)

**Qwen2.5-7B-Instruct changed the preferred answer 681 times in 3,200 label exchanges and four times in 800 identical repeats.** The excess was 20.78 percentage points [18.34, 23.22]. All 7,200 generated choices were readable. Combining opposite orders reduced error relative to a single call. The registered claim of a better, more stable two-call rule remains unresolved.

[Preregistration](PREREG.md) at [7b8d767](https://github.com/brando90/correlation-is-not-trust/commit/7b8d7672b78bc4dc6b370314c1802f9dcb84e773) · [Numerical results](results/analysis50.json) · [Independent implementation](results/verification50.json) · [Batch checks](results/batch50.json)

## Registered decisions

Using the next 800 eligible dialogues from Anthropic HH-RLHF Helpful Base, we crossed text order, assignment of field names A and B, and order of letters in the instruction. Each comparison concerns response identity. When labels change, choosing the same letter switches the winner. The repeated prompt was identical to layout 000 and issued in another batch. The published preference is the target. It does not establish which answer is factually correct.

| Difference in percentage points | Estimate | Simultaneous 95% interval | Required lower bound | Decision |
|---|---:|---:|---:|---|
| Expected rating error minus summed margin error | +1.00 | [−2.33, 4.38] | >0 | Unresolved |
| Agreement with length fallback error minus summed margin error | −0.86 | [−3.20, 1.42] | >0 | Unresolved |
| Single label switch rate minus two-order instability | +11.97 | [9.34, 14.53] | >10 | Unresolved |
| Generated label switch rate minus identical repeat switch rate | +20.78 | [18.34, 23.22] | >10 | Supported |

We drew 20,000 paired bootstrap samples of 800 dialogues with replacement (NumPy seed 2026122651). Each draw keeps all presentations of each sampled dialogue together. The two tails each use probability 0.025/4. The first hypothesis requires all three of the first three criteria. None passed. Every upper endpoint still exceeds its proposed threshold, so failure to pass cannot establish the opposite. The generated-choice hypothesis stands separately. All other intervals below are marginal descriptive 95% intervals.

## What two calls bought

| Rule | Preference error in percent [95% interval] | Calls for 800 decisions | Expected input tokens |
|---|---:|---:|---:|
| Longer answer | 39.69 [36.31, 43.00] | 0 | 0 |
| One comparison | 32.67 [30.33, 35.05] | 800 | 253,269.5 |
| Two modal ratings | 32.81 [30.19, 35.44] | 1,600 | 469,570 |
| Two expected ratings | 31.38 [28.25, 34.63] | 1,600 | 469,570 |
| Sum of oriented logit differences | 30.38 [27.45, 33.31] | 1,600 | 506,539 |
| Keep agreement, otherwise choose the longer answer | 29.52 [26.73, 32.36] | 1,600 | 506,539 |

All 800 dialogues contribute equally. The costs average over presentations, excluding audit-only controls and padding. Single calls average over both text orders. The two-order rules average over both field assignments and both instruction orders. An unresolved tie costs half an error. The margin rule adds the two logit differences after orienting each toward the same response. It improved on a single comparison by 2.30 points [1.00, 3.58]. Resolving disagreements by length needs only the letters and text lengths. Expected ratings use all five digit logits. Both are credible alternatives in this sample. The results do not establish equivalence.

## Instability and readout

- Greedy generation returned A or B on every call. The model switched answers on 681/3,200 label exchanges, 21.28% [19.41, 23.19], and 4/800 identical repeats, 0.50% [0.13, 1.00]. The unreadable-answer bounds coincide. The 7,200 generated letters matched the restricted first-step choice in the same call, including the repeats. These readouts share a forward pass.
- After combining orders, 131/1,600 field exchanges yielded opposite nonzero sums, 8.19% [6.63, 9.81]. Another 18 had a zero sum under at least one assignment. Counting these as unstable gives 149/1,600, 9.31% [7.69, 11.06].
- Reversing the order of letters in the instruction switched 10.97% [9.84, 12.13] of decisions. Exchanging the positions of the texts switched 30.41% [28.03, 32.81]. The label result holds text position and instruction order fixed.
- In an additional diagnostic, matching batch size and padded width left 237/1,125 label switches and 0/291 repeat switches. With different dimensions there were 444/2,075 and 4/509. The subsets differ. Matching shape does not isolate a causal mechanism.
- In an exploratory calculation, choosing the better or worse field assignment after seeing each reference gave 26.00% [23.09, 28.94] and 34.75% [31.59, 37.94] error. These are sensitivity limits. Neither policy is available before observing the reference.

## Verification and scope

Transformers 4.55.4 and PyTorch 2.7.0+cu126 ran the native template with bfloat16 and SDPA on one RTX A4000. The collector finished in 1,512 seconds with no retries or new charges. It recorded 6,400 main comparisons, 800 repeats and 1,600 individual ratings, totaling 8,800 requests, 2,748,993 input tokens without padding and 14,400 comparison output tokens including termination. The rating outputs discarded one token per rating. The [metadata](results/qwen.meta.json) identify the model revision and input hashes.

The two implementations agree on all four primary quantities, decisions and interval endpoints to absolute tolerance 1e−12. The verifier was written from the registration without seeing the first implementation or the new outcomes. Both use the same collected data and bootstrap seed. We verified separate batches for all 800 repeats and no shared normalized opening turn or complete response across the two 800-dialogue samples. Near duplicates, training exposure and rater overlap are unknown. These are two samples from the same source. Comparing the 7B run with the three earlier models would mix a model change with a sample change.
