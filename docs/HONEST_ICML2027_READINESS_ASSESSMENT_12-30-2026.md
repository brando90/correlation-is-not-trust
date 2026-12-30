# Honest ICML 2027 Readiness & Award Assessment — 12-30-2026 (Post Exp 57)

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/docs/HONEST_ICML2027_READINESS_ASSESSMENT_12-30-2026.md>

**TLDR:** Exp 57 did not establish the preregistered joint within-RewardBench dissociation at 100 pairs per arm. The paper is still a plausible ICML 2027 Main Track poster after a human editorial pass, and it is not an award paper.

Date: 2026-12-30
As of 2026-12-30 17:23 CST. Exp 57 `PREREG.md` landed at `91275de` before any model call. All `2,000/2,000` calls finished; `1,982/2,000` valid. Crosscheck `max_diff = 0.0`. `$0.00` extra spend.

## Bottom-Line Honest Verdict

| Venue / Outcome | Wave 2 post-QA (12-29-2026) | Wave 3 after Exp 57 (12-30-2026) |
|---|---:|---:|
| **ICML 2027 Score** | `6.2–7.1 / 10` | **`6.0–6.8 / 10`** |
| **ICML 2027 Main Accept** | `~55%–70%` | **`~50%–65%`** |
| **ICML 2027 Spotlight** | `~5%–15%` | **`~4%–12%`** |
| **ICML Best Paper / Award** | `<0.3%` (NO) | **NO (`<0.3%`)** |
| **TMLR Acceptance** | `~75%–95%` | **`~75%–95%`** |

**Honestly, what is the state of this project?** The core scientific thesis still holds: judge LLMs that match human ratings still fail axiomatic properties, and Exp 56 still shows Arena drift persisting under native think on the same `Qwen3-14B` weights. What Wave 3 changed is the mechanism story. The benchmark family and within-regime prompt template were held fixed, while task domain and verifiability still varied together. Native think raised accuracy on both verifiable and preference arms and *reduced* preference-arm switch excess from `+16.0` to `+6.5` pp. Exp 57 did not establish the preregistered joint dissociation at 100 pairs per arm: preference switching above `3.0` pp and above the verifiable arm was not established.

**Is it ready to submit to ICML 2027?** As a Main Track poster, only after Brando and Sanmi's editorial pass, and with Exp 57 reported as a failed joint test rather than a confirmation. As an award paper: no.

**True target venue:** ICML 2027 Main Track. **Award:** NO.

**Single `#1` blocker experiment for the next wave:** a larger-`n` or Arena shared-prompt follow-up that measures whether the remaining preference-arm native-think excess (`+6.5` pp, nominal CI excludes `0`) is stable, because Exp 57 did not establish the preregistered joint dissociation at 100 pairs per arm.

## What Exp 57 measured
Folder: [`experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/`](../experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/results.md)

- `H57B` SUPPORTED: verifiable native minus bare 1-call accuracy `+14.75` pp, nominal `[+9.375, +20.50]`, Bonferroni `m=3` `[+8.25, +21.96]`.
- `H57A` ELIMINATED_OR_NOT_ESTABLISHED: preference native excess Bonferroni `[+1.66, +12.50]` pp; lower bound `<= 3.0`.
- `H57C` NOT_SUPPORTED: preference-minus-verifiable native excess nominal `[-5.50, +17.50]` pp, Bonferroni `[-6.5, +19.0]` pp includes `0`.
- Joint `H57` NOT_SUPPORTED.

## Remaining non-compute polish
1. Two-hour editorial cohesion pass on Sections 3–6.
2. OpenReview upload remains human-owned.
