# Exp 18 results: selection uncertainty of human-metric judge picks

**As of:** 2026-12-13 (America/Los_Angeles). **Status:** complete. PREREG commit `3170d9f`; loader fix `4d7b09e` (the parity-only pass showed `items.jsonl` needs Exp 07's `p1..p5 -> all5_ratings` reduction; after it, full-sample parity is exact, |diff| < 5e-7, for all 17 configs on raw Spearman, `RPS`, `CE` and `TVD`). Run on SNAP skampere1 CPU, `B = 2000`, seed `20261128`, 16 processes, about 7 minutes per variant, $0. Outputs: `results/summary.json` (primary), `results/summary_rater.json` (secondary, adds rater resampling). Aggregates only; no human rating row leaves skampere1. Disclosure: an 8-draw smoke test was run (and its verdict lines seen) before the full run; nothing was changed after it.

**Judge LLMs:** the 17 Exp 17 configs (`gpt-6-astra` via Codex CLI, `claude-opus-5-5` via Claude Code CLI, Qwen3.6-27B, Qwen3-Coder-30B-A3B, Qwen3-14B, Qwen3.5-9B, Qwen2.5-7B, phi-4 via vLLM). No new judge calls.

## Bottom line

1. **Human metrics cannot tell the two top judges apart; Lean-grounded decisions can.** Paired over human-side resamples, `RPS(gpt-6-astra K=3) − RPS(claude-opus-5-5)` = 0.008 [-0.009, 0.054] and the raw-Spearman difference = 0.037 [-0.076, 0.175]: both include 0. Their best-of-n loss difference on Lean decisions is 0.286 [0.167, 0.408] (weakened statements) and 0.333 [0.208, 0.451] (over-constrained): both exclude 0. `H18-indistinguishable`: **SUPPORTED** (same for the K=5 astra config, and with rater resampling).
2. **Which judge a human metric picks is close to a coin flip.** In `POOLED_H1` the modal `RPS` pick is chosen in only 36.5% of draws (27.3% with rater resampling); `CORR`'s modal pick in 43.2%. `H18-rps-fragile`: **SUPPORTED**. `CE` behaves like `RPS`.
3. **Once selection uncertainty is included, none of the Exp 17 regret contrasts is significant.** `H18-corr-vs-rps`, `H18-human-vs-prop (CORR)` and `H18-human-vs-prop (RPS)` are all **INCONCLUSIVE** (every confirmatory interval includes 0, in both variants). Point estimates keep Exp 17's order on the weakened decision: property audit < `RPS` < `CORR` in expected loss.

So Exp 17's PARTIAL (property audit beats correlation) and REFUTED (proper score beats property audit) were both conditional on one lucky or unlucky fixed pick. Neither direction survives human-side resampling. What does survive is the reason they flip: human-agreement metrics, proper or not, do not separate judges whose eval decisions differ by about 0.3.

## Preregistered verdicts

| Hypothesis | Primary | Rater-resampling variant |
|---|---|---|
| `H18-corr-vs-rps` | INCONCLUSIVE | INCONCLUSIVE |
| `H18-human-vs-prop` (`CORR − PROP_x`) | INCONCLUSIVE | INCONCLUSIVE |
| `H18-human-vs-prop` (`RPS − PROP_x`) | INCONCLUSIVE | INCONCLUSIVE |
| `H18-rps-fragile` | SUPPORTED (modal 0.365) | SUPPORTED (0.273) |
| `H18-indistinguishable` | SUPPORTED | SUPPORTED |

## Expected best-of-n loss per selection arm (`POOLED_H1`, primary; mean over 2000 draws, 95% percentile interval)

`CORR+CAL` = `CORR` exactly (Exp 17).

| Decision | `CORR` (= `CORR+CAL`) | `RPS` | `PROP_x` | `ORACLE` | `RAND` |
|---|---|---|---|---|---|
| `D1_weak_xfer` | 0.468 [0.184, 0.647] | 0.358 [0.151, 0.632] | 0.259 [0.144, 0.377] | 0.181 | 0.482 |
| `D1_overc_xfer` | 0.319 [0.025, 0.500] | 0.184 [0.000, 0.490] | 0.217 [0.000, 0.500] | 0.040 | 0.389 |
| `D1` | 0.482 [0.189, 0.666] | 0.368 [0.159, 0.670] | 0.250 [0.136, 0.371] | 0.236 | 0.580 |
| `D2` pairwise | 0.107 [0.020, 0.182] | 0.069 [0.017, 0.201] | 0.028 [0.015, 0.046] | 0.025 | 0.189 |
| `D3_weak` ladder | 0.256 [0.070, 0.395] | 0.167 [0.060, 0.387] | 0.098 [0.057, 0.153] | 0.087 | 0.289 |
| strict `D1s` | 0.000 | 0.000 | 0.000 | 0.000 | 0.003 |

Contrasts (`POOLED_H1`, primary):

| Decision | `CORR − RPS` | `CORR − PROP_x` | `RPS − PROP_x` |
|---|---|---|---|
| `D1_weak_xfer` | 0.110 [-0.260, 0.372] | 0.209 [-0.053, 0.399] | 0.099 [-0.067, 0.379] |
| `D1_overc_xfer` | 0.135 [-0.298, 0.425] | 0.103 [-0.385, 0.430] | -0.033 [-0.439, 0.406] |
| `D1` | 0.114 [-0.277, 0.389] | 0.232 [-0.030, 0.417] | 0.118 [-0.045, 0.414] |
| `D2` | 0.039 [-0.113, 0.143] | 0.079 [-0.007, 0.155] | 0.041 [-0.009, 0.171] |
| `D3_weak` | 0.089 [-0.204, 0.282] | 0.158 [-0.015, 0.294] | 0.069 [-0.048, 0.275] |

Replication (primary, `D1_weak_xfer` / `D1_overc_xfer`): `P_10_11` `CORR − PROP_x` 0.194 [0.000, 0.402] / 0.154 [-0.269, 0.445], `RPS − PROP_x` 0.090 [0.000, 0.389] / 0.027 [-0.298, 0.413]; `P_15` `CORR − PROP_x` 0.137 [0.000, 0.329] / 0.019 [-0.089, 0.132]. Lower bounds of exactly 0.000 do not count as wins (rule: > 1e-12). In `POOLED_ALL17` the property audit (which can pick the `ENTAIL_MED3` rubric) has expected loss 0.019 vs 0.426 (`CORR`) and 0.318 (`RPS`) on the weakened decision, intervals touching 0; secondary and confounded by rubric choice (Exp 14 Caveat 1).

Pick probabilities (`POOLED_H1`, primary): `CORR` e15_astra_k3 0.432, e10_astra 0.297, e10_opus 0.115. `RPS` e14_opus_h1single 0.365, e10_opus 0.274, e10_astra 0.126, e14_astra_h1single 0.120. In `P_15` (no opus) both rules pick astra_k3 most of the time (0.985 and 0.847).

## Caveats

1. The intervals are wide because every source of noise is in: human train tasks, human held-out tasks, and 19 to 22 Lean decision tasks. With this task count the experiment cannot detect a selection-rule difference of about 0.1 to 0.2 in loss.
2. `PROP_x` is computed on the resampled decision tasks (in-sample on tasks, never on the decision's defect kind, no human data). Its narrower interval partly reflects that it is not exposed to human-side noise at all; that is the point of a property audit but should be stated.
3. Ties not inversions, as in Exp 17: strict-inversion loss is about 0 for every rule.
4. Human items are the VeriBench human study only (one domain, 5 raters per item).
