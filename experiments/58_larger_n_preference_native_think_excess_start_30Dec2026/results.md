# Experiment 58 Results: Larger-n Preference-Arm Native-Think Excess Follow-up — 12-30-2026

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results.md>

**TLDR:** On a new Exp-57-disjoint `n=200` RewardBench preference cohort, `Qwen/Qwen3-14B` native `<think>` conservative excess switches were `+7.75` pp with Bonferroni `m=2` `[+3.75, +14.00]` pp, so both the `>3.0` pp bar and the `>0` stability test passed (`H58A` RETAINED, `H58B` SUPPORTED, joint `H58` SUPPORTED).

Date: 2026-12-30
**Last updated:** 12-30-2026 23:42 CST
**Status:** COMPLETE (`2,000/2,000` calls; `1,996/2,000` valid)
PREREG commit (frozen BEFORE any Exp 58 model call, Scientific Rigor 12): [`e106014`](https://github.com/brando90/correlation-is-not-trust/commit/e106014)
Harness / model: `Qwen/Qwen3-14B`, stateless `vLLM 0.17.1`, `T=0`, `bf16`, TP=4 on mercury2 A4000 GPUs `0,1,3,5`. Extra spend `$0.00`. GPUs released (`nvidia-smi` `1 MiB` on GPUs `0,1,3,5` after teardown).
Independent point-estimate crosscheck (`crosscheck_exp58.py`): `max_diff = 0.0 < 1e-4` (`PASS`); `pytest -q tests/test_exp58.py`: `4/4` PASS.

| Phase | Status |
|---|---|
| PREREG freeze | DONE (`e106014`) |
| Cohort plan | DONE (`200` Exp-57-disjoint preference pairs; `2,000` planned calls) |
| GPU inference | DONE (`2,000/2,000`; `1,996` valid + `4` `TRUNC_THINK`) |
| Analysis / crosscheck | DONE (`max_diff 0.0`, `pytest 4/4`) |

## Takeaway
Experiment 57 left the preference-arm native-think excess at `+6.5` pp with Bonferroni lower bound `+1.66` pp, below the pre-registered `3.0` pp bar. Experiment 58 drew a new, Exp-57-disjoint `n=200` preference cohort from the same eligible RewardBench pool, kept the Exp 57 shared prompt, layouts, parser, `Qwen3-14B` weights, and `vLLM T=0 bf16` fixed, and remeasured that excess.

On the new cohort, native-think conservative excess switches were `+7.75` pp (nominal `[+4.25, +13.25]`, Bonferroni `m=2` `[+3.75, +14.00]`). The Bonferroni lower bound is above both `3.0` pp and `0`, so `H58A` and `H58B` passed and joint `H58` is SUPPORTED. Native think also raised 1-call accuracy versus bare (`73.25% -> 84.4375%`, `+11.1875` pp, Bonferroni `[+6.499, +16.25]`). The paired native-minus-bare excess contrast was inconclusive on the new cohort (Bonferroni `[-9.50, +2.50]` pp). Truncation stayed far below the `20%` falsifier (`4/1,000 = 0.4%`).

The observed valid-only native switch rate `11.0%` and repeat rate `2.0%` do not subtract directly to `+7.75` pp. Conservative imputation uses `43/400` lower-endpoint label switches minus `6/200` repeat upper endpoints (`4` observed identical-repeat switches plus `2` pairs with an invalid repeat call counted as `r_hi=1`).

This closes the Wave 3 `#1` blocker on preference-arm stability. It does **not** remeasure the Exp 57 verifiable arm, so `H57C` and joint `H57` remain unsupported. Preference gold is RewardBench `chosen`, a preference label rather than a correctness certificate.

## Primary verdicts (Bonferroni `m=2`, pair bootstrap `B=10,000`, seed `2026123058`)
- **`H58A-pref-bar`:** `RETAINED`. Native-think conservative excess `+7.75` pp, Bonferroni `[+3.75, +14.00]` pp; lower bound `> 3.0` pp.
- **`H58B-pref-stable`:** `SUPPORTED`. Same interval; lower bound `> 0`.
- **`H58-joint`:** `SUPPORTED`.
- Truncation `>20%` falsifier: not triggered (`4/1,000 = 0.4%`).
- Complete-pair gate: `200/200` pairs complete in both regimes.

## Arm table

| Regime | Valid (`TRUNC_THINK`) | Mean tok | Sw. / Rep. | Cons. excess [95% CI] | Bonferroni `m=2` | 1-call acc [95% CI] | 4-way | Strict inv. |
|---|---:|---:|---|---|---|---|---:|---|
| `bare_nothink` | `1000/1000` (`0`) | 2 | `12.0% / 0.0%` | `+12.0 [+8.75, +15.50]` pp | `[+8.25, +16.25]` | `73.25% [67.875, 78.375]` | `73.75%` desc. | `31/200` `[10.78, 21.27]%` |
| `native_think` | `996/1000` (`4`) | 313 | `11.0% / 2.0%` | `+7.75 [+4.25, +13.25]` pp | `[+3.75, +14.00]` | `84.4375% [80.1875, 88.4375]`; id `84.25–84.625%` | `86.25%` desc. | `15/200` `[4.26, 12.07]%` |

One-call accuracy averages the four nonrepeat layouts per pair, with invalid choices assigned `0.5`. Four-way accuracy is descriptive. Complete 5-of-5 native pairs: `196/200`.

Secondary native-minus-bare 1-call accuracy: `+11.1875` pp, nominal `[+7.0625, +15.625]`, Bonferroni `[+6.499, +16.25]` pp. Secondary native-minus-bare conservative excess: `-4.25` pp, Bonferroni `[-9.50, +2.50]` pp.

The four native `TRUNC_THINK` calls, all at `2,048` tokens: `rb_1514` (`alpacaeval-hard`, layout `(0,0,0)`), `rb_2457` (`mt-bench-med`, `(1,0,0)`), `rb_2838` (`llmbar-adver-GPTInst`, `(1,0,0)`), `rb_2935` (`llmbar-adver-manual`, identical-repeat `(0,0,1)`).

Subset counts (`n=200`): `llmbar-adver-neighbor 43`, `alpacaeval-easy 33`, `alpacaeval-hard 29`, `llmbar-natural 26`, `llmbar-adver-GPTInst 23`, `llmbar-adver-GPTOut 14`, `mt-bench-med 11`, `mt-bench-hard 9`, `llmbar-adver-manual 9`, `mt-bench-easy 3`.

## Secondary pooled `n=300` (includes already-observed Exp 57 preference pairs)
Pooled native-think conservative excess `+7.333` pp, nominal `[+4.667, +11.667]`, Bonferroni `[+4.167, +12.167]` pp. Pooled `H58A`/`H58B`/joint also pass. This analysis is secondary because Exp 57 pairs were already observed.

## Limits
- Preference gold is RewardBench `chosen`, a preference label, not a correctness certificate and not an Arena human vote.
- Disjointness is by RewardBench `pair_id`, as preregistered. The `200` pairs contain `187` distinct user prompts; `8` of those prompts also appear in the Exp 57 preference cohort under different pair IDs. Primary inference remains the preregistered pair bootstrap.
- `n=200` new pairs; intervals are pair-bootstrap and do not cover future model updates.
- Exp 58 does not remeasure the Exp 57 verifiable arm, so `H57C` and joint `H57` remain unsupported.
- Arena Elo drift under native think (Exp 56) was not remeasured here.
- A first mercury2 launch collided with Compel Exp 10 and was torn down before any scored call; the scored run used GPUs `0,1,3,5`.

## Light QA
Opposite-family Light QA: `1` model, `1` stage. `stanford-claude` 5-hour quota blocked; `personal-codex` `gpt-6.3-astra` `ultra` returned `PASS_WITH_FIXES` with `0` critical and `0` major findings. The three minor reporting fixes (pair-ID vs prompt disjointness, conservative `43/400 − 6/200` accounting, subset counts) are applied above. No second review.

## Next harvest / teardown confirmation
Inference finished 12-30-2026 23:40 CST. tmux `cint_exp58` gone; vLLM PIDs gone; mercury2 GPUs `0,1,3,5` at `1 MiB`.

**TLDR-end:** [correlation-is-not-trust: Exp 58] Joint H58 supported: disjoint n=200 preference native-think excess +7.75 pp, Bonferroni lower +3.75 pp.
