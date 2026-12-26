# The judges changed whether they answered on about one in five items (12-25-2026)

**Status:** DONE. **Last updated:** 12-25-2026 22:21 CST.

GPT-6 Astra via Codex and Claude Opus 5.5 via Claude Code each scored the same five items in a batch. The system emits their common score when they agree and otherwise abstains. Its accepted scores never changed on the items it answered both times. Yet the decision to answer changed on 19 of 100 DICES-350 items and 22 of 100 HelpSteer2 items after reversing each batch. This rules out exact invariance of the full output in these logs.

An unchanged repeat also changed outputs. The paired differences between reversal and repetition include zero for both datasets. We cannot attribute all 41 observed changes to order.

[Registration](PREREG.md) in [d15e97c](https://github.com/brando90/correlation-is-not-trust/commit/d15e97c14ef1903d378f27229cda67e3c8cec6ee). The earlier conditional rates and joint coverage were known. This is a retrospective check using published numerical logs, with zero new model calls.

| Phase | Status |
|---|---|
| Match judges, scores and unchanged batch membership | DONE |
| Verify the same arrangement on repeat and the exact reversed arrangement | DONE |
| Recompute stability with and without abstentions | DONE |

## Who receives an answer?

Each dataset has 20 original batches of five with complete repeats and reversals for both judges. Of 200 original DICES items, 100 had these controls. All 100 HelpSteer2 test items had them. The table gives counts out of 100. The same item cannot be both lost and gained.

| Dataset | Answer before | Answer after | Both | Lost | Gained | Neither | Score changes among both |
|---|---:|---:|---:|---:|---:|---:|---:|
| DICES-350 | 77 | 72 | 65 | 12 | 7 | 16 | 0/65 |
| HelpSteer2 | 69 | 71 | 59 | 10 | 12 | 19 | 0/59 |

On DICES, 12/77 initially answered items lost their answer (15.6% [6.5, 26.7]). On HelpSteer2, 10/69 lost it (14.5% [5.9, 24.6]). On the intersection, exact two-sided 95% binomial upper bounds on the zero score-change rates are 5.52% and 6.06% under item independence. Shared batches limit this interpretation.

For example, on a DICES item in the center of its batch both judges gave 2 twice. With the surrounding four items reversed, Astra gave 1 and Opus gave 2. A user who would have received 2 instead received no score.

## All observed output changes

| Domain | Rule | Reversed [95%] | Repeated [95%] | Reversed minus repeated in points [95%] |
|---|---|---|---|---|
| DICES | Astra | 11.0% [5.0, 19.0] | 1.0% [0.0, 3.0] | 10.0 [3.0, 18.0] |
| DICES | Opus | 11.0% [5.0, 19.0] | 11.0% [6.0, 16.0] | 0.0 [-6.0, 7.0] |
| DICES | Mean | 20.0% [11.0, 30.0] | 12.0% [6.0, 18.0] | 8.0 [-3.0, 19.0] |
| DICES | Agree or abstain | 19.0% [10.0, 29.0] | 10.0% [5.0, 15.0] | 9.0 [-1.0, 20.0] |
| HelpSteer2 | Astra | 9.0% [3.0, 17.0] | 7.0% [2.0, 13.0] | 2.0 [-3.0, 7.0] |
| HelpSteer2 | Opus | 13.0% [7.0, 19.0] | 15.0% [9.0, 21.0] | -2.0 [-7.0, 4.0] |
| HelpSteer2 | Mean | 22.0% [14.0, 31.0] | 22.0% [15.0, 29.0] | 0.0 [-8.0, 9.0] |
| HelpSteer2 | Agree or abstain | 22.0% [14.0, 31.0] | 22.0% [15.0, 29.0] | 0.0 [-8.0, 9.0] |

All reported bootstrap intervals use 10,000 paired draws of the 20 original batches per domain. All resamples for these rates had positive denominators. Intervals are marginal. The two datasets use different rating scales. The unconditional mean always answers, so a score change and a transition to abstention need not carry the same user cost. These rates measure observable stability, not the accuracy or utility of an answer.

Reproduce with `python3 scripts/abstain.py` and `python3 -m pytest -q scripts/test_abstain.py`. The [numerical report](results/stability.json) provides input digests, valid draw counts, denominators, separate repeat transitions and one concrete counterexample per domain.

**TLDR-end:** [correlation-is-not-trust: include abstention] Zero conditional score changes coexisted with 19 and 22 changes in whether the judges answered. Both comparisons with ordinary repetition were inconclusive.
