# Results: Experiment 23 — Frontier Forced-Choice Pairwise Judging on Lean & RewardBench (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `1716eaa`
Harnesses: `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `$0.00`); `gpt-6-astra` (Codex CLI, `~/.codex-vals` on Mac & `~/.codex-stanford` on `skampere1`, `$0.00`).

## Takeaway (Stage 2 RewardBench 2/2 Frontier Judges COMPLETE — `2,444/2,444` calls, `0` invalid; `H23-frontier-math-strict` = FALSIFIED)
- **Preregistered verdict `H23-frontier-math-strict` = FALSIFIED:** Both frontier judges stay well below the `>= 0.02` strict-inversion threshold on RewardBench `math-prm` (`gpt-6-astra` `0/447`, CP95 $\le 0.0082$; `claude-opus-5-5` `2/447 = 0.0045`, bootstrap upper `0.0112`, CP95 $\le 0.0161$).
- **Both frontier judges nearly eliminate RewardBench `math-prm` & `hep-python` strict inversions compared to open-weight judges (Exp 19 / Exp 24C):**
  - **`gpt-6-astra` (Codex CLI, `1,222/1,222` calls, `0` invalid):** **`0/164` (`0.00%`, CP95 $\le 2.22\%$)** strict inversions & `0/164` flips (`100.0%` acc) on `hep-python`; **`0/447` (`0.00%`, CP95 $\le 0.82\%$)** strict inversions & `0/447` flips (`100.0%` acc) on `math-prm` (`P(first) = 0.5000` on both).
  - **`claude-opus-5-5` (Claude Code CLI, `1,222/1,222` calls, `0` invalid):** **`0/164` (`0.00%`, CP95 $\le 2.22\%$)** strict inversions & `0/164` flips (`100.0%` acc) on `hep-python`; **`2/447` (`0.45%` `[0.00%, 1.12%]`, CP95 $\le 1.61\%$)** strict inversions & `2/447` flips (`99.33%` acc, `rt_loss = 0.0067 [0.0011, 0.0145]`) on `math-prm`.
  - **Paired frontier comparison (`Opus - Astra` on `math-prm`, `n = 447`):** `Δacc = -0.0067 [-0.0145, -0.0011]`, `Δci = +0.0045 [0.0000, +0.0112]`; `0.0000` difference on `hep-python` (`n = 164`).
  - **Cross-family agreement (`Astra ∩ Opus`, Exp 28A) & 7-open-weight comparison:** Individual open-weight judges strictly invert `3.8%–15.2%` of `math-prm` pairs (Exp 19); the per-order 7-judge majority vote strictly inverts `37/447 = 8.28% [5.82%, 10.96%]` (Exp 24C), while `25/447` pairs are strictly inverted by `>=4/7` individual open-weight judges and `124/447` by `>=1/7`. Both `Opus` inversions (`rb__math-prm__4825`, `rb__math-prm__5077`) appear in the `124/447` open-weight union (`1/2` in the `25/447` `>=4/7` subset). Cross-family agreement (`Astra ∩ Opus`) achieves **`0/443 = 0.00%` (CP95 $\le 0.83\%$) joint strict inversions at `99.11%` coverage on `math-prm`** and **`0/164 = 0.00%` (CP95 $\le 2.22\%$) at `100.0%` coverage on `hep-python`**.
- **Scope note:** Under forced-choice pairwise comparison on verifiable math/code (`RewardBench`), frontier judges are nearly axiom-clean (`99.3%–100.0%`), consistent with their severe pointwise failures on Lean, DICES-350, and HelpSteer2 arising from format/domain differences—though domain, potential public-benchmark exposure, and the pending matched Stage 1 Lean pairwise comparison remain confounds.
- **Stage 1 Lean queue:** `gpt-6-astra` Stage 1 Lean (`245` pairs = `490` calls) remains queued in `skampere1` tmux `cint_codex_queue` (`stanford-codex`).

## Stage 2 RewardBench Table (`2/2` Frontier Judges + Open-Weight Reference)
| Judge LLM (Harness) | Subset | $n$ pairs | Strict Inv (`k/n`) | Strict Inv [95% CI] | Order Flip | Avg Acc | 2-Order RT Loss | `P(first)` |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `gpt-6-astra` (Codex CLI) | `hep-python` | `164` | `0/164` | `0.0000 [0.0000, 0.0000]` (CP95 $\le 0.0222$) | `0.0000` | `1.0000` | `0.0000` | `0.5000` |
| `gpt-6-astra` (Codex CLI) | `math-prm` | `447` | `0/447` | `0.0000 [0.0000, 0.0000]` (CP95 $\le 0.0082$) | `0.0000` | `1.0000` | `0.0000` | `0.5000` |
| `claude-opus-5-5` (Claude Code CLI) | `hep-python` | `164` | `0/164` | `0.0000 [0.0000, 0.0000]` (CP95 $\le 0.0222$) | `0.0000` | `1.0000` | `0.0000` | `0.5000` |
| `claude-opus-5-5` (Claude Code CLI) | `math-prm` | `447` | `2/447` | `0.0045 [0.0000, 0.0112]` (CP95 $\le 0.0161$) | `0.0045` | `0.9933` | `0.0067` | `0.4978` |
| *Cross-family agree (`Astra` $\cap$ `Opus`)* | `math-prm` | `443/447` (`99.1%`) | `0/443` | `0.0000` (joint strict inv = `0`) | — | `1.0000` | `0.0000` | — |
| *Ref: 7-open-weight majority (Exp 24C)* | `math-prm` | `447` | `37/447` | `0.0828 [0.0582, 0.1096]` | — | — | — | — |

## Artifacts
- Per-pair choices CSVs: `results/choices_astra_codex_rb.csv` (`1,222` calls, `0` invalid), `results/choices_opus55_claude_rb.csv` (`1,222` calls, `0` invalid)
- Summary JSON: `results/summary_exp23.json`
