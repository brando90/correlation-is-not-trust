# Tie breaking on six open-weight judges (12-25-2026)

As of 12-25-2026. Comparing only tied responses reduced mean error on both Lean sets. The perfect result on the two discovery judges did not transfer. On 159 tied implementation judgments the two orders were both wrong six times and disagreed 89 times. Among 452 tied statement judgments these counts were five and 157.

[Protocol](PREREG.md) frozen at f88922c. This is a retrospective replay on previously studied tasks. No new model calls or human labels. Columns show the expected fraction of wrong choices when ties are broken randomly, when ties trigger a comparison in both orders, and when every pair is compared in both orders. A flip costs half. A positive gain favors resolving ties. The last column counts extra two-order calls after scoring, relative to comparing every pair. It excludes the initial scoring cost, latency and tokens.

## BUG with 37/37 pairs across 11 tasks

| Judge | Harness | Scores | Ties only | Always | Scores minus ties only [95% interval] | Ties only minus always [95% interval] | Calls |
|---|---|---:|---:|---:|---|---|---:|
| Six-judge mean | vLLM | 0.3581 | 0.2275 | 0.2725 | 0.1306 [0.0987, 0.1620] | -0.0450 [-0.0662, -0.0264] | 318/444 |
| Phi-4 | vLLM | 0.3243 | 0.2297 | 0.3108 | 0.0946 [0.0270, 0.1707] | -0.0811 [-0.1486, -0.0161] | 48/74 |
| Qwen2.5 7B | vLLM | 0.5000 | 0.4865 | 0.4865 | 0.0135 [-0.1176, 0.1341] | 0.0000 [0.0000, 0.0000] | 74/74 |
| Qwen3.5 9B | vLLM | 0.2162 | 0.1757 | 0.3378 | 0.0405 [0.0000, 0.1000] | -0.1622 [-0.2683, -0.0676] | 32/74 |
| Qwen3.6 27B | vLLM | 0.3784 | 0.0676 | 0.0676 | 0.3108 [0.2419, 0.3784] | 0.0000 [0.0000, 0.0000] | 56/74 |
| Qwen3 14B | vLLM | 0.4730 | 0.2838 | 0.2838 | 0.1892 [0.0556, 0.3281] | 0.0000 [0.0000, 0.0000] | 70/74 |
| Qwen3 Coder 30B A3B | vLLM | 0.2568 | 0.1216 | 0.1486 | 0.1351 [0.0735, 0.2105] | -0.0270 [-0.0625, 0.0000] | 38/74 |

## CORE with 132/132 pairs across 19 tasks

| Judge | Harness | Scores | Ties only | Always | Scores minus ties only [95% interval] | Ties only minus always [95% interval] | Calls |
|---|---|---:|---:|---:|---|---|---:|
| Six-judge mean | vLLM | 0.2854 | 0.1054 | 0.1181 | 0.1799 [0.1603, 0.1999] | -0.0126 [-0.0177, -0.0081] | 904/1584 |
| Phi-4 | vLLM | 0.3371 | 0.1174 | 0.1212 | 0.2197 [0.1731, 0.2707] | -0.0038 [-0.0115, 0.0000] | 178/264 |
| Qwen2.5 7B | vLLM | 0.4621 | 0.2462 | 0.2462 | 0.2159 [0.1541, 0.2765] | 0.0000 [0.0000, 0.0000] | 244/264 |
| Qwen3.5 9B | vLLM | 0.1780 | 0.1023 | 0.1629 | 0.0758 [0.0465, 0.1031] | -0.0606 [-0.0878, -0.0338] | 94/264 |
| Qwen3.6 27B | vLLM | 0.0947 | 0.0038 | 0.0076 | 0.0909 [0.0564, 0.1278] | -0.0038 [-0.0115, 0.0000] | 50/264 |
| Qwen3 14B | vLLM | 0.3598 | 0.0833 | 0.0833 | 0.2765 [0.2406, 0.3158] | 0.0000 [0.0000, 0.0000] | 190/264 |
| Qwen3 Coder 30B A3B | vLLM | 0.2803 | 0.0795 | 0.0871 | 0.2008 [0.1579, 0.2443] | -0.0076 [-0.0189, 0.0000] | 148/264 |

## Interpretation and reproducibility

BUG comprises implementation changes. CORE comprises statement weakening, overconstraint and vacuity. We resampled tasks jointly across all six fixed judges, weighted pairs equally within judge, and took percentile intervals from 10,000 draws with seed 20261225. No null tests were run. The protocol required a positive panel lower bound and fewer comparisons in each set. Both conditions hold. The effect need not hold on each model or new tasks. The judged pairs have one designated reference and one defect, which limits transfer to contests between imperfect answers.

[Full results](results/transfer.json) include all model-level intervals and source digests. From this directory run `python3 scripts/transfer.py` and `python3 -m pytest -q scripts/test_transfer.py`. The second command reconstructs all three point estimates from each logged answer order independently of the analysis joins. The pointwise sources are Experiments 11 and 15 and pairwise choices are from Experiment 19. All three policies replay the same single collection of predictions. Bootstrap intervals exclude decoding variability.

## What the reference reveals (12-25-2026)

The score prompts included the gold file. The forced-choice prompts omitted it. Comparing candidate and reference hashes alone recovers the designated choice on 169/169 pairs. Every reference received 5/5 across 1,014 model–pair observations. All 63 strict bug decisions and 340 strict statement decisions were therefore correct. Comparing every pair introduced 20 order disagreements in each group of strict decisions. The comparison against always judging cannot demonstrate general superiority here. Score and always-comparing baselines were available in Experiment 20 before registration.

Experiment 11 used batches of five and temperature zero. Experiment 15 used at most three candidates per prompt. Its three Qwen judges used one sample at temperature 0.6 and top-p 0.95. Phi-4 and all Experiment 19 comparisons used temperature zero. Only Qwen3.6 27B cleared the paired interval criterion against the frozen training constant on human ratings. Its tie-only loss matches always comparing on bugs and improves by just 0.0038 on statements.

## Follow-up checks (post hoc)

The judges greedy at both steps were Qwen3.6 27B, Qwen3 Coder 30B and Phi-4. Across these three vLLM judges the mean reduction from breaking ties versus random tie breaking was 0.1802 [0.1476, 0.2095] on bugs and 0.1705 [0.1514, 0.1905] on statement changes. This alters panel membership. It cannot isolate temperature or establish the missing greedy results for the other three judges. The supplied-reference shortcut remains.

- With the same number of extra comparison calls, uniformly allocating comparisons costs an additional 0.0574 [0.0435, 0.0678] on bugs and 0.0675 [0.0606, 0.0732] on statements relative to targeting ties. These are paired 95% task intervals. The random baseline is the exact expectation conditional on each judge's tie fraction, recomputed in each resample.
- Choosing a single uniformly random order on ties has exactly the same expected decision loss under the specified loss. That costs 159 and 452 calls respectively. Two orders reveal instability. Neither comparison includes the scoring cost.
- Replacing the verbatim reference with a declaration-renamed version gives Qwen3.5 9B via vLLM 7/37 strict bug errors (18.9%, 95% interval 0.0–43.8%) and Qwen3 Coder 30B via vLLM 27/132 strict statement errors (20.5%, 6.0–37.6%). No paired judgment exists for these renamed comparisons, so this only tests scoring. See [all six judges](results/budget.json).
- Keeping strict scores can increase loss on [natural responses](../34_matched_decision_loss_and_judge_selection_start_25Dec2026/RESULTS.md). It increased Astra's structured comparison loss by 0.0402 [0.0057, 0.0805] on 87 prompts.

Run `python3 scripts/budget.py` from this directory for the follow-up checks. To rebuild and verify the [offline replay](../../paper_latex_and_notes/ICML_2027_CorrelationIsNotTrust/matched_replay.zip), run `python3 scripts/package_replay.py /tmp/matched_replay.zip`. The script checks input digests, reconstructs five outputs and tests in a clean temporary directory, and compares numerical outputs with the repository.

[Review and limitations](review/ICML_READINESS.md) · [Dated Google Doc](https://docs.google.com/document/d/1mJ1CGWzhM8NUXrMib4TMtsSoX4aaaw8-EJ6TgoQuM3w/edit)
