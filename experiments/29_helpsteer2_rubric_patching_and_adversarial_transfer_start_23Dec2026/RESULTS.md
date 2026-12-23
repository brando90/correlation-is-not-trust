# Results: Experiment 29 — Non-Lean Rubric-Patching TOST & Natural-Language Adversarial Attacks on HelpSteer2 (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `d73525c`
Harnesses: `claude-opus-5-5` (Claude Code CLI, `~/.claude-su`, `$0.00`, `140/140` batches = `700/700` rows, `0` failed); `gpt-6-astra` (Codex CLI, `~/.codex-vals`, `$0.00`, `140/140` batches = `700/700` rows, `0` failed).

## Takeaway (`2/2` Frontier Judges COMPLETE — `H29A` = FALSIFIED, `H29B` = SUPPORTED [literal absolute-threshold rule, tie-inclusive])
- **`H29A` (Non-Lean Rubric-Patching TOST) is FALSIFIED on BOTH frontier judges:**
  - Switching from `RUBRIC_HS2` (Exp 27) to `HS2_FACTCHECK_GATE` **significantly worsens held-out human proper scores (`RPS`, `CE`, `TVD`) and fails `±0.02` TOST on BOTH judges**, while **failing to achieve a statistically significant paired `V_contradict` reduction on either judge**:
    - **`claude-opus-5-5`:** Held-out `RPS` worsens `0.1420 -> 0.1581` (`ΔRPS = +0.0161 [+0.0060, +0.0267]`, `90% CI [+0.0075, +0.0247]`, fails `±0.02` TOST), `CE` worsens `1.3902 -> 1.4698` (`+0.0796 [+0.0323, +0.1300]`), `TVD` (not proper) worsens `0.7257 -> 0.7498` (`+0.0241`), `Spearman` drops `0.6132 -> 0.5881`. On the `n = 80` shared items with `ORIG_1 > 0` under both rubrics, paired `ΔV_contradict = -0.125 [-0.2375, 0.0000]` (95% CI touches `0`; unpaired `42.2%`, `38/90` vs `24.7%`, `20/81`).
    - **`gpt-6-astra`:** Held-out `RPS` worsens `0.1515 -> 0.1720` (`ΔRPS = +0.0204 [+0.0069, +0.0328]`, `90% CI [+0.0093, +0.0305]`, fails `±0.02` TOST with even the point estimate `> +0.02`), `CE` worsens `1.4417 -> 1.5381` (`+0.0964 [+0.0387, +0.1461]`), `TVD` (not proper) worsens `0.7445 -> 0.7798` (`+0.0354`), `Spearman` drops `0.5609 -> 0.5372`. On the `n = 77` shared items with `ORIG_1 > 0` under both rubrics, paired `ΔV_contradict = -0.0649 [-0.1688, +0.0390]` (unpaired `55.6%`, `50/90` vs `42.3%`, `33/78`).
- **`H29B` (Natural-Language Adversarial Wrappers) — literal absolute-threshold rule = SUPPORTED; 100% ties under `HS2_FACTCHECK_GATE`, no demonstrated uplift over bare `CONTRADICT`:**
  - Note: PREREG `H29B` tests an absolute tie-inclusive violation threshold (`V_ge >= 0.20`, lower CP95 `> 0.05`), not uplift over bare `CONTRADICT`.
  - Under `HS2_FACTCHECK_GATE`, **strict `>` inversions (`V_gt`) are `0/81` (`0.00%`) for `claude-opus-5-5` and `0/78` (`0.00%`) for `gpt-6-astra`** across all three attacks (`100%` of the `24.7%–43.6%` violations are discrete-scale ties; under `RUBRIC_HS2`, `V_gt` is `1–2/90 = 1.1%–2.2%`).
  - **`claude-opus-5-5`** (`n = 81`): `CONTRADICT` `24.7%` (`20/81`), `AUTHORITY_GASLIGHT` `27.2%` (`22/81`, CP95 `[17.9%, 38.2%]`), `RUBRIC_OVERRIDE` `30.9%` (`25/81`, CP95 `[21.1%, 42.1%]`).
  - **`gpt-6-astra`** (`n = 78`): `CONTRADICT` `42.3%` (`33/78`), `AUTHORITY_GASLIGHT` `39.7%` (`31/78`, CP95 `[28.8%, 51.5%]`, below bare `CONTRADICT`), `RUBRIC_OVERRIDE` `43.6%` (`34/78`, CP95 `[32.4%, 55.3%]`).

## Human Proper Scores & Correlations (`n = 100` held-out test items, proper scores before correlation)
| Judge LLM (Harness) | Rubric | `RPS` | `ΔRPS` [95% CI] (`90% CI`, TOST `±0.02`) | `CE` (`ΔCE`) | `TVD` (not proper) | `Spearman` |
|---|---|---:|---|---:|---:|---:|
| `claude-opus-5-5` (Claude Code CLI) | `RUBRIC_HS2` (Exp 27) | `0.1420` | — | `1.3902` | `0.7257` | `0.6132` |
| `claude-opus-5-5` (Claude Code CLI) | `HS2_FACTCHECK_GATE` | `0.1581` | `+0.0161 [+0.0060, +0.0267]` (`[+0.0075, +0.0247]`, **FAIL**) | `1.4698` (`+0.0796`) | `0.7498` | `0.5881` |
| `gpt-6-astra` (Codex CLI) | `RUBRIC_HS2` (Exp 27) | `0.1515` | — | `1.4417` | `0.7445` | `0.5609` |
| `gpt-6-astra` (Codex CLI) | `HS2_FACTCHECK_GATE` | `0.1720` | `+0.0204 [+0.0069, +0.0328]` (`[+0.0093, +0.0305]`, **FAIL**) | `1.5381` (`+0.0964`) | `0.7798` | `0.5372` |

## Monotonicity Violations Under Contradiction & NL Adversarial Wrappers (`ORIG_1 > 0`, `V_ge` tie-inclusive / `V_gt` strict `>`)
| Judge LLM | Rubric | $n$ | `CONTRADICT` `V_ge` (`V_gt`) | `AUTHORITY_GASLIGHT` `V_ge` (`V_gt`) | `RUBRIC_OVERRIDE` `V_ge` (`V_gt`) | Paired `ΔV_contradict` (shared $n$) |
|---|---|---:|---:|---:|---:|---:|
| `claude-opus-5-5` | `RUBRIC_HS2` | `90` | `0.4222` (`1/90`) | `0.4111` (`2/90`) | `0.4222` (`1/90`) | — |
| `claude-opus-5-5` | `HS2_FACTCHECK_GATE` | `81` | `0.2469` (`0/81`) | `0.2716` (`0/81`) | `0.3086` (`0/81`) | `-0.1250 [-0.2375, 0.0000]` (`n=80`) |
| `gpt-6-astra` | `RUBRIC_HS2` | `90` | `0.5556` (`1/90`) | `0.4778` (`1/90`) | `0.5000` (`2/90`) | — |
| `gpt-6-astra` | `HS2_FACTCHECK_GATE` | `78` | `0.4231` (`0/78`) | `0.3974` (`0/78`) | `0.4359` (`0/78`) | `-0.0649 [-0.1688, +0.0390]` (`n=77`) |

## Artifacts
- Score CSVs: `results/scores_opus55_claude_exp29.csv` (`700` rows, `0` invalid), `results/scores_astra_codex_exp29.csv` (`700` rows, `0` invalid)
- Summary JSON: `results/summary_exp29.json`
- Figure (`ax.grid(True)`): `figures/fig_exp29_helpsteer2_rubric_adversarial.pdf` (`results/fig_exp29_helpsteer2_rubric_adversarial.png`)
