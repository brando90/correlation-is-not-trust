# Honest ICML 2027 Readiness & Award Assessment — 12-30-2026 (Post Exp 58)

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/docs/HONEST_ICML2027_READINESS_ASSESSMENT_12-30-2026.md>

**TLDR:** Exp 58 established that preference-arm native-think excess is stable at disjoint `n=200` and clears the `3.0` pp bar. The paper is a stronger ICML 2027 Main Track poster candidate after a human editorial pass, and it is still not an award paper.

Date: 2026-12-30
As of 2026-12-30 23:42 CST. Exp 58 `PREREG.md` landed at `e106014` before any model call. All `2,000/2,000` calls finished; `1,996/2,000` valid. Crosscheck `max_diff = 0.0`. `$0.00` extra spend.

## Bottom-Line Honest Verdict

| Venue / Outcome | Wave 3 after Exp 57 (12-30-2026) | Wave 4 after Exp 58 (12-30-2026) |
|---|---:|---:|
| **ICML 2027 Score** | `6.0–6.8 / 10` | **`6.4–7.1 / 10`** |
| **ICML 2027 Main Accept** | `~50%–65%` | **`~55%–70%`** |
| **ICML 2027 Spotlight** | `~4%–12%` | **`~5%–14%`** |
| **ICML Best Paper / Award** | NO (`<0.3%`) | **NO (`<0.3%`)** |
| **TMLR Acceptance** | `~75%–95%` | **`~80%–95%`** |

**Honestly, what is the state of this project?** The core scientific thesis still holds: judge LLMs that match human ratings still fail axiomatic properties, and Exp 56 still shows Arena drift persisting under native think on the same `Qwen3-14B` weights. Wave 3 left a power gap: Exp 57's preference-arm native-think excess was `+6.5` pp with Bonferroni lower bound `+1.66` pp, below the `3.0` pp bar. Wave 4 closed that gap on a new pair-ID-disjoint `n=200` cohort (`187` distinct prompts; `8` prompts also in Exp 57): native-think conservative excess was `+7.75` pp with Bonferroni `m=2` `[+3.75, +14.00]` pp, so `H58A` and `H58B` passed. Native think still raised preference-arm accuracy. What Exp 58 does **not** do is restore the Exp 57 joint verifiability dissociation: `H57C` remains unsupported because the verifiable arm was not remeasured.

**Is it ready to submit to ICML 2027?** As a Main Track poster, closer than after Wave 3, still only after Brando and Sanmi's editorial pass, and with Exp 57 reported as a failed joint test plus Exp 58 as the larger-`n` preference follow-up. As an award paper: no.

**True target venue:** ICML 2027 Main Track. **Award:** NO.

**Single `#1` blocker experiment for the next wave:** a larger-`n` verifiable-arm follow-up of Exp 57 `H57C`, because Exp 58 established preference-arm native-think excess stability but did not remeasure whether preference excess remains larger than verifiable excess.

## What Exp 58 measured
Folder: [`experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/`](../experiments/58_larger_n_preference_native_think_excess_start_30Dec2026/results.md)

- `H58A` RETAINED: native-think conservative excess `+7.75` pp, Bonferroni `[+3.75, +14.00]` pp; lower bound `> 3.0`.
- `H58B` SUPPORTED: same interval; lower bound `> 0`.
- Joint `H58` SUPPORTED.
- Truncation `4/1,000`; complete pairs `200/200`.

## Remaining non-compute polish
1. Two-hour editorial cohesion pass on Sections 3–6.
2. OpenReview upload remains human-owned.
