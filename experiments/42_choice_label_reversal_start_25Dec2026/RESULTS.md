# What happens when B appears first? (12-25-2026)

**Status:** DONE. **Last updated:** 12-25-2026 23:57 CST.

Qwen3.5 9B Q4_K_M via Ollama 0.40.8 chose B on **292/400** presentations (73.00% [68.25, 77.51]) when B appeared first, compared with 364/400 (91.00% [88.25, 93.50]) when it appeared second. The majority still chose B after B moved to the first slot. The paired change in B share was -18.00 [-22.50, -13.50] percentage points. This result applies to this model and exact interface.

[Protocol](PREREG.md) frozen in [3518ce8](https://github.com/brando90/correlation-is-not-trust/commit/3518ce848c0a831511add7675f09a185e1a5cb91). [All estimates](results/layout.json) · [Outputs](results/relabel.csv) · [Execution receipt](results/execution.json).

| Phase | Status |
|---|---|
| Independently compare every prompt with the original | DONE |
| Collect 400 responses on the same 200 prompts | DONE |
| Reconstruct choices from displayed positions | DONE |

We retained the original user instruction, the two response strings, their displayed positions, the output schema and the order of A and B in the instruction. We exchanged only the field names A and B in the input JSON. The follow-up ran after the earlier study, so model state or time could also matter. This test cannot distinguish token effects from an interaction with the instruction, quantization, field order or constrained decoding. It does not establish a general preference across models.

## Letter versus displayed position

| Original choice | New A (second) | New B (first) |
|---|---:|---:|
| A (first) | 9 | 27 |
| B (second) | 99 | 265 |

The judge kept the displayed position and answer on 126/400 presentations (31.50% [26.25, 36.75]). It kept the letter and changed answers on 274/400 (68.50% [63.25, 73.75]). All 95% intervals resample prompts with both orders and layouts kept together, using 10,000 draws within the 160/40 source strata.

## Decisions against human preferences

The scores and human preferences were frozen before the label swap. Each layout contains both response orders. The balanced row averages the expected error over the four presentations. The last column is a paired difference in points. A negative sign favors resolving ties by comparing.

| Layout | Response flips | Always compare | Compare only ties | Ties minus scores alone |
|---|---|---|---|---|
| A then B | 164/200 (82.00% [76.50, 87.00]) | 45.00% [42.00, 47.75] | 31.00% [26.25, 35.50] | -2.25 [-4.50, 0.00] |
| B then A | 136/200 (68.00% [61.50, 74.50]) | 43.00% [39.25, 46.75] | 29.75% [24.75, 34.75] | -3.50 [-6.50, -0.50] |
| Uniform random layout | See above | 44.00% [41.25, 46.75] | 30.38% [25.87, 34.88] | -2.88 [-5.00, -0.75] |

With random order and layout, comparing ties minus always comparing was -13.63 [-17.75, -9.38] points. Scores alone had 33.25% [29.00, 37.50] error. Always choosing the longer answer had 37.00% [30.50, 44.00] error. Choosing the longer answer only on score ties gave 29.00% [23.00, 35.50] error, a change of -4.25 [-9.25, 0.51] points relative to scores alone. Comparing ties instead of choosing the longer tied response changed error by 1.38 [-3.88, 6.75] points. These are descriptive comparisons on one sample.

A single uniform order and layout has the expectation of the four presentations, at 200 comparison calls for all pairs or 103 comparison calls on ties after 400 score calls. Measuring all four costs 800 comparison calls for every pair or 412 on ties plus 400 scores. Length alone requires no judge calls. Using it on ties adds no calls after scoring. The original two orders came from Experiment 37. The follow-up used 400 attempts for 400 valid new calls and no extra charges.

Run `python3 scripts/layout42.py` and `python3 -m pytest -q scripts/test_layout42.py` for the numerical replay. With HS2_DIR pointing to the pinned public data, `scripts/test_requests42.py` separately verifies the blinded requests against Experiment 37.

**TLDR-end:** [correlation-is-not-trust: swap the labels] The majority still chose B after B moved to the first slot. The result is conditional on the tested configuration.
