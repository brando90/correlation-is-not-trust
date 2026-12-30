# Honest ICML 2027 Readiness & Award Assessment — 12-30-2026 (Wave 3 in progress)

**Doc link:** <https://github.com/brando90/correlation-is-not-trust/blob/main/docs/HONEST_ICML2027_READINESS_ASSESSMENT_12-30-2026.md>

**TLDR:** Wave 3 is closing Exp 56's disclosed Arena-versus-RewardBench domain/prompt confound with pre-registered Exp 57. Until those `2,000/2,000` calls are scored, the Wave 2 verdict stands: ICML 2027 `6.2–7.1/10`, Award NO.

Date: 2026-12-30
As of 2026-12-30 17:16 CST. Exp 57 `PREREG.md` landed at `91275de` before any model call. Harvested cells: `1,772/2,000`. Primary `H57` tests are unscored.

## Bottom-Line Honest Verdict

| Venue / Outcome | Wave 2 post-QA consensus (12-29-2026) | Wave 3 status (12-30-2026) |
|---|---:|---:|
| **ICML 2027 Score** | **`6.2–7.1 / 10`** | Unchanged until Exp 57 is scored |
| **ICML 2027 Main Accept** | **`~55%–70%`** | Unchanged until Exp 57 is scored |
| **ICML 2027 Spotlight** | **`~5%–15%`** | Unchanged until Exp 57 is scored |
| **ICML Best Paper / Award** | **`<0.3%` (NO)** | **NO** |
| **TMLR Acceptance** | **`~75%–95%`** | Unchanged |

**Honestly, is the paper ready to submit?** Not yet as an award paper, and only borderline-to-solid as an ICML 2027 Main Track poster after a human editorial pass. The scientific claim is real: judge large language models (LLMs) that match human ratings still fail axiomatic properties. The remaining scientific hole Wave 3 is attacking is the disclosed confound that Chatbot Arena and RewardBench differ in both verifiability and domain.

**`#1` blocker experiment:** finish and score [`experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/`](../experiments/57_within_rewardbench_verifiability_split_start_30Dec2026/).

## What Wave 3 is testing
Exp 57 holds RewardBench family, one shared preference-style prompt ("which response is better overall"), `Qwen/Qwen3-14B` weights, and `vLLM T=0 bf16` fixed, then splits `n=100` verifiable math/code pairs from `n=100` chat/preference pairs. Exp 56 RewardBench CSVs are not reused because those calls used domain-specific "strictly correct" prompts.

## Remaining non-compute polish
1. Two-hour editorial cohesion pass on Sections 3–6 (`Exp. NN` tags).
2. OpenReview upload remains human-owned.

This file will be rewritten with scored Exp 57 numbers, 95% intervals, and a recalibrated verdict once the preference `native_think` arm finishes.
