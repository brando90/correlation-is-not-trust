# A short answer prefix for Phi (12-26-2026)

**The prefix made the parser perform worse.** On 200 prompts with both label assignments, 0/400 completions after the prefix met the one-letter rule. On the same two layouts of the original experiment, 21/400 did. The paired change was −5.25 percentage points [−8.25, −2.75], contradicting the [preregistered](PREREG.md) improvement of at least 20 points. The interval resamples entire prompts 20,000 times. Zero successes across 200 independent prompts permits an exact two-sided 95% upper limit of 1.83% for a prompt with any success. The zero-event bootstrap alone understates that uncertainty.

The model was Microsoft Phi 3.5 Mini Instruct, bfloat16 in Transformers 4.55.4 with greedy decoding. The 12:15 CST run on mercury2 RTX A4000 GPU 8 completed all 600 requests in 270 seconds with no retries or paid calls. The prefix added three tokens to each matching input. All 600 outputs, including the repeats, reached the 16-token limit and failed the strict parser. We saved no text. The data cannot tell us whether a longer output contained a choice or whether the judge was accurate. Parse failures cannot be counted as either stable or inconsistent decisions.

| Condition | Main parse rate | Known label comparisons | Known repeats | Possible preference error |
|---|---:|---:|---:|---:|
| Original 000 and 010 only | 5.25% [2.75, 8.25] | 6/200, 2 switches | 6/200, 0 switches | 2.75–97.5% |
| With prefix | 0% | 0/200 | 0/200 | 0–100% |

The original denominator here is a fixed subset of the 1,600 main calls in [Experiment 47](../47_generated_verdicts_start_26Dec2026/RESULTS.md). None of the earlier choices was replaced. This separate study targets one deliberately selected failure case. [Numerical bounds and paired intervals](results/summary49.json).
