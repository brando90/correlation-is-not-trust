# Experiment 57 Results: Within-RewardBench Verifiability Split under a Shared Preference Prompt — 12-30-2026

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results.md>

**TLDR:** On identical `Qwen/Qwen3-14B` weights and one shared preference prompt, native `<think>` raised verifiable 1-call accuracy `+14.75` pp (`H57B` SUPPORTED) but preference-arm excess switches fell to `+6.5` pp with Bonferroni lower bound `+1.66` pp, below the pre-registered `3.0` pp bar (`H57A` ELIMINATED_OR_NOT_ESTABLISHED; `H57C` and joint NOT_SUPPORTED).

Date: 2026-12-30
As of 2026-12-30 17:22 CST
**Status:** COMPLETE (`2,000/2,000` calls; `1,982/2,000` valid)
PREREG commit (frozen BEFORE any Exp 57 model call, Scientific Rigor 12): [`91275de`](https://github.com/brando90/correlation-is-not-trust/commit/91275de)
Harness / model: `Qwen/Qwen3-14B`, stateless `vLLM 0.17.1`, `T=0`, `bf16`, TP=4 on mercury2 A4000 GPUs `0–3`. Extra spend `$0.00`. GPUs released (`nvidia-smi` `1 MiB` on GPUs `0–9` after teardown).
Independent point-estimate crosscheck (`crosscheck_exp57.py`): `max_diff = 0.0 < 1e-4` (`PASS`); `pytest -q tests/test_exp57.py`: `3/3` PASS.

| Phase | Status |
|---|---|
| PREREG freeze | DONE (`91275de`) |
| Cohort plan | DONE (`100` verifiable + `100` preference; `2,000` planned calls) |
| GPU inference | DONE (`2,000/2,000`; `1,982` valid + `18` invalid/`TRUNC_THINK`) |
| Analysis / crosscheck | DONE (`max_diff 0.0`, `pytest 3/3`) |

## Takeaway
Experiment 56 left a disclosed confound: Chatbot Arena and RewardBench differ in both verifiability and domain, and Exp 56 used domain-specific RewardBench prompts. Experiment 57 held RewardBench family, one shared "which response is better overall" prompt template, `Qwen3-14B` weights, `vLLM T=0 bf16`, and five crossed layouts fixed, then split `n=100` verifiable math/code pairs (`50` math-prm + `50` hep-python) from `n=100` chat/preference pairs. The benchmark family and prompt template were held fixed; task domain and verifiability still varied together.

Native `<think>` still raised accuracy on the verifiable arm (`82.0% -> 96.75%`, `+14.75` pp, nominal `[+9.375, +20.50]`, Bonferroni `m=3` `[+8.25, +21.96]` pp; worst-case id bounds `[+13.0, +16.5]` pp). Exp 57 did not establish the preregistered joint dissociation at 100 pairs per arm: preference-arm native-think conservative excess switches were `+6.5` pp (nominal `[+2.5, +11.5]`, Bonferroni `[+1.66, +12.5]`), so the pre-registered `> 3.0` pp lower-bound rule failed. Native think also reduced preference excess switches versus bare (`+16.0 -> +6.5` pp; paired Bonferroni `[-18.0, -1.0]` pp). Preference-minus-verifiable native-think excess was inconclusive (nominal `[-5.50, +17.50]`, Bonferroni `[-6.5, +19.0]` pp).

This does **not** erase Exp 56's Arena result. It does mean the paper cannot treat Exp 56 as a clean verifiability-only mechanism once the RewardBench family and prompt template are held fixed.

## Primary verdicts (Bonferroni `m=3`, pair bootstrap `B=10,000`, seed `2026123057`)
- **`H57A-pref-persistence`:** `ELIMINATED_OR_NOT_ESTABLISHED`. Preference `native_think` conservative excess `+6.5` pp, Bonferroni `[+1.66, +12.5]` pp; lower bound `<= 3.0` pp.
- **`H57B-verifiable-accuracy`:** `SUPPORTED`. Paired native minus bare 1-call accuracy `+14.75` pp, nominal `[+9.375, +20.50]` pp, Bonferroni `[+8.25, +21.96]` pp.
- **`H57C-switch-dissociation`:** `NOT_SUPPORTED`. Native-think preference-minus-verifiable excess nominal `[-5.50, +17.50]` pp, Bonferroni `[-6.5, +19.0]` pp includes `0`.
- **`H57-joint`:** `NOT_SUPPORTED`.
- Truncation `>20%` falsifier: not triggered (`3.4%` verifiable native, `0.2%` preference native).

## Arm table

| Arm / regime | Valid (`TRUNC_THINK`) | Mean tok | Sw. / Rep. | Cons. excess [95% CI] | Bonferroni `m=3` | 1-call acc [95% CI] | 4-way | Strict inv. |
|---|---:|---:|---|---|---|---|---:|---|
| Verifiable `bare_nothink` | `500/500` (`0`) | 2 | `12.0% / 0.0%` | `+12.0 [+7.5, +17.0]` pp | `[+6.5, +18.0]` | `82.0% [75.75, 87.75]` | `83.5%` desc. | `7/100` `[2.86, 13.89]%` |
| Verifiable `native_think` | `483/500` (`17`) | 546 | `1.5% / 0.0%` | `-4.0 [-9.0, +10.0]` pp | `[-10.0, +11.5]` | `96.75% [94.0, 98.875]`; id `95.0–98.5%` | `99.0%` desc. | `1/100` `[0.03, 5.45]%` |
| Preference `bare_nothink` | `500/500` (`0`) | 2 | `16.0% / 0.0%` | `+16.0 [+10.5, +21.5]` pp | `[+9.5, +23.0]` | `72.5% [65.25, 79.5]` | `72.5%` desc. | `12/100` `[6.36, 20.02]%` |
| Preference `native_think` | `499/500` (`1`) | 307 | `10.5% / 3.0%` | `+6.5 [+2.5, +11.5]` pp | `[+1.66, +12.5]` | `86.75% [81.25, 91.75]` | `89.0%` desc. | `5/100` `[1.64, 11.28]%` |

One-call accuracy averages the four nonrepeat layouts per pair, with invalid choices assigned `0.5`. Four-way accuracy is descriptive. Math / code 1-call accuracy (`50` math-prm + `50` hep-python): verifiable bare `69.0%` / `95.0%`; verifiable native `96.25%` / `97.25%`.

Secondary preference native-minus-bare 1-call accuracy: `+14.25` pp, Bonferroni `[+7.75, +21.5]` pp. Secondary bare preference-minus-verifiable excess: `+4.0` pp, Bonferroni `[-5.0, +13.0]` pp.

The single preference native invalid call was `rb_2462` (`mt-bench-med`) identical-repeat layout, `TRUNC_THINK` at `2,048` tokens. Complete 5-of-5 preference native pairs: `99/100`.

## Limits
- Preference gold is RewardBench `chosen`, a preference label, not a correctness certificate and not an Arena human vote.
- `n=100` pairs per arm (`50` math-prm + `50` hep-python on the verifiable arm); the frozen plan has `100` distinct preference prompts. Intervals are pair-bootstrap and do not cover future model updates.
- The benchmark family and prompt template were held fixed; task domain and verifiability still varied together.
- Exp 56 RewardBench CSVs were not reused because those calls used domain-specific "strictly correct" prompts.
- Arena Elo drift under native think (Exp 56) was not re-measured here.

## Next harvest / teardown confirmation
Inference finished 12-30-2026 17:20 CST. tmux `cint_exp57` gone; PIDs `2190904`/`2192716` gone; mercury2 GPUs `0–9` at `1 MiB`.

**TLDR-end:** [correlation-is-not-trust: Exp 57] Joint H57 not supported: verifiable accuracy rose, preference switch persistence missed the 3 pp bar.
