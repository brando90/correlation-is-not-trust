# People preferred the higher-rated answer in all ten disputed cases (12-25-2026)

As of 12-25-2026. The published pair preferences agreed with the original correctness ordering for all ten cases where GPT-6 Astra via Codex and Claude Opus 5.5 via Claude Code had chosen the lower-rated answer in both orders. The same held for all ten control pairs, where both judges chose the higher-rated answer twice. The new evidence gives no support to the hypothesis that direct preferences more often favor the judges' alternative in the disputed group.

[Protocol](PREREG.md) frozen in [189abbf](https://github.com/brando90/correlation-is-not-trust/commit/189abbff2e36bb04d085f1f0dcfc3ed81e5236ae). The 20 original IDs came from the Experiment 32C packet. We used archived pair preferences from the same annotation task in [NVIDIA HelpSteer2-Preference](https://huggingface.co/datasets/nvidia/HelpSteer2/tree/990b2711a36180dd19d9c94b8627844866f8982a) under CC BY 4.0. No new people were contacted. This is an external annotation check on selected cases. It cannot establish factual truth, independence of annotators across channels, or consistency of the same person over time.

## Matched responses

| Group | Pairs matched | Lower-rated answer preferred [exact 95% interval] | Individual preference support [95% interval] | Cross-rater correctness reversals [95% interval] |
|---|---:|---|---|---|
| Joint disagreements | 10/10 | 0/10 [0%, 30.85%] | 10.5% [2.0%, 19.5%] | 7.88% [2.80%, 12.95%] |
| Joint agreement controls | 10/10 | 0/10 [0%, 30.85%] | 8.0% [2.0%, 14.0%] | 4.40% [1.60%, 7.60%] |
| Full natural sample | 86/87 preference, 87/87 correctness | 1/86 [0.03%, 6.31%] | 7.38% [4.88%, 10.12%] | 4.06% [2.73%, 5.51%] |

The two-sided Fisher exact test gave p = 1.00. The interval is wide with ten prompts. The primary comparison is inconclusive about the difference between groups. Individual preferences comprise 38 votes on the ten disputed pairs and 41 votes on the controls. We give half credit for indifference, average within prompt and weight the prompts equally. The last column compares all combinations of the published individual correctness ratings across the two responses to a prompt, counting strict reversals. Both secondary intervals resample prompts 10,000 times.

None of the five earlier possible reference errors, three ambiguous cases or two apparent shared judge errors received an aggregate preference for the lower-rated response. This weakens an explanation based on human preferences diverging from the correctness ordering. The five original classifications remain unverified interpretations. We retain all original labels.

## Choice error on the common subset

Averaging the two orders charges half an error for a flip. The one preference reversal, hs2val_0070_0071, received a flip from both judges. Its loss therefore stays at half under either human ordering. The remaining missing preference, hs2val_0477_0476, places the overall reversal fraction between 1/87 and 2/87.

| Judge and harness | Complete pairs | Correctness error [95% interval] | Preference error [95% interval] | Paired difference [95% interval] |
|---|---:|---|---|---|
| GPT-6 Astra via Codex | 86/87 | 19.77% [11.63%, 28.49%] | 19.77% [11.63%, 28.49%] | 0 [0, 0] |
| Opus 5.5 via Claude Code | 85/87 | 15.29% [8.24%, 22.94%] | 15.29% [8.24%, 22.94%] | 0 [0, 0] |

Every observed per-prompt difference is exactly zero. A bootstrap over these prompts therefore gives a degenerate interval. This neither estimates equivalence on other prompts nor resolves the selected-case factual dispute. All prior pairs were selected for a large correctness gap. The independent preference screen in Experiment 37 excludes them.

## Reproduction

Download validation.jsonl.gz, train.jsonl.gz, preference/preference.jsonl.gz and disagreements/disagreements.jsonl.gz from the pinned source, storing each under its basename in one off-repository directory. Set HS2_DIR to that directory, run `python3 scripts/check.py "$HS2_DIR"` and `python3 -m pytest -q scripts/test_check.py` with HS2_DIR exported. [All joined numerical records](results/check.json) link the direct labels and exact matched case IDs. [The second implementation](scripts/test_check.py) maps voting signs to actual response text before checking each decision.

**Last updated:** 12-25-2026 22:12 CST

| Phase | Status |
|---|---|
| Human preference joins and independent check | DONE |

**TLDR-end:** [correlation-is-not-trust: direct preferences back the higher rating on all 20 selected cases]
