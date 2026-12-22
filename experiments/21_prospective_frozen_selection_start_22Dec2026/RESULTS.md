# RESULTS 21 (2026-12-22): Prospective Frozen Property-Audit Selection vs Human-RPS Selection (with Selection Uncertainty)

- **PREREG commit (before execution):** `ae98c2d` (`PREREG.md`)
- **Status:** Complete (`480/480` clean judgments, `0` invalid `score_0_5` rows; `$0.00` extra spend).
- **Lanes & models used:** `vals-codex` (`gpt-6-astra`, `medium` effort; failover after `stanford-codex` workspace credits exhausted) for `astra_h1` (`60/60`) and `astra_entail` (`180/180`); `stanford-claude` (`claude-opus-5-5`, default effort) for `opus_h1` (`60/60`) and `opus_entail` (`180/180`).
- **Lean 4.37.1 verification:** All 20 prospective function-specification tasks (`tasks/prospective_lean4_tasks.lean`, 81 theorems, 0 `sorry`) compile cleanly.

## Bottom line (Transparent Null Boundary Result)

**All three confirmatory hypotheses (`H21-prospective-weak`, `H21-prospective-overc`, `H21-prospective-combined`) are `NOT SUPPORTED`.** On brand-new, self-contained **one-line** Lean 4 function specifications, both `H1_SINGLE` and `ENTAIL_MED3` easily spot weakenings (`0.000` weakening loss across all 4 frozen configs; zero ceiling ties), while over-constraining decision loss persists at `0.500` (`1.00` tie rate) for both `gpt-6-astra` configs and drops only modestly from `0.300` (`0.60` tie rate) to `0.200` (`0.40` tie rate) for `claude-opus-5-5` (within-model `ΔL_overc = +0.091 [0.000, +0.200]`, `P(PROP > RPS) = 0.864`; pooled 4-config `ΔL_overc = +0.034 [-0.300, +0.375]`).

| Hypothesis | Verdict | Pooled 4-Config `RPS - PROP` [95% joint-boot CI] | Within `gpt-6-astra` | Within `claude-opus-5-5` |
|---|---|---|---|---|
| `H21-prospective-weak` | **NOT SUPPORTED** | `+0.000 [0.000, 0.000]` | `+0.000 [0.000, 0.000]` | `+0.000 [0.000, 0.000]` |
| `H21-prospective-overc` | **NOT SUPPORTED** | `+0.034 [-0.300, +0.375]` | `+0.000 [0.000, 0.000]` | `+0.091 [0.000, +0.200]` |
| `H21-prospective-combined` | **NOT SUPPORTED** | `+0.023 [-0.150, +0.188]` | `+0.000 [0.000, 0.000]` | `+0.046 [0.000, +0.100]` |

## Per-Configuration Prospective Losses (`n = 20` Lean 4.37.1 Certified Tasks)

| Frozen Config | Judgments (invalid) | `D1_weak_prosp` (inv / tie) | `D1_overc_prosp` (inv / tie) | Combined Loss |
|---|---:|---:|---:|---:|
| `gpt-6-astra × H1_SINGLE` | 60 (0) | `0.000` (0.00 / 0.00) | `0.500` (0.00 / 1.00) | `0.250` |
| `gpt-6-astra × ENTAIL_MED3` | 180 (0) | `0.000` (0.00 / 0.00) | `0.500` (0.00 / 1.00) | `0.250` |
| `claude-opus-5-5 × H1_SINGLE` | 60 (0) | `0.000` (0.00 / 0.00) | `0.300` (0.00 / 0.60) | `0.150` |
| `claude-opus-5-5 × ENTAIL_MED3` | 180 (0) | `0.000` (0.00 / 0.00) | `0.200` (0.00 / 0.40) | `0.100` |

## Scientific Interpretation
1. **Why weakening was `0.000` for all configs:** Unlike multi-theorem VeriBench formalizations (where `H1_SINGLE` suffers `0.289–0.531` ceiling-tie weakening loss in Exps 14/20A), one-line synthetic function specifications make weakened postconditions immediately visible to both rubrics.
2. **Why over-constraining stayed high (`0.500` for `gpt-6-astra`):** Both rubrics allow or fail to penalize strictly stronger specifications on one-line specs, revealing a real prospective boundary of `ENTAIL_MED3` on `gpt-6-astra`.
3. **Implication for prospective selection:** Prospective selection gains did not materialize on one-line synthetic specs where baseline rubrics already achieve `0.000` weakening loss; future prospective tests should target richer multi-theorem formalization tasks where baseline ceiling ties occur.
