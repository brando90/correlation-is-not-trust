# Results: Experiment 23 — Frontier Forced-Choice Pairwise Judging on Lean & RewardBench (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `1716eaa`
Harnesses: `claude-opus-5-5` (Claude Code CLI, `~/.claude-vals` / `~/.claude-su`, `$0.00`); `gpt-6-astra` (Codex CLI, `~/.codex-vals` on Mac & `~/.codex-stanford` on `skampere1`, `$0.00`).

## Takeaway (Stage 2 RewardBench `claude-opus-5-5` COMPLETE — `1,222/1,222` calls, `0` invalid)
- **Frontier pairwise judging nearly eliminates RewardBench `math-prm` strict inversions compared to open-weight judges (Exp 19 / Exp 24C):**
  - On **`hep-python`** (`n = 164` pairs, `328` calls): `claude-opus-5-5` achieves **`0/164` (`0.00%`, CP95 upper `2.22%`) strict inversions**, **`0/164` (`0.00%`) order flips**, and **`100.0%` both-order accuracy** (`P(first) = 0.5000`).
  - On **`math-prm`** (`n = 447` pairs, `894` calls): `claude-opus-5-5` achieves **`2/447` (`0.45%` `[0.00%, 1.12%]`, CP95 upper `1.61%`) strict inversions**, **`2/447` (`0.45%`) order flips**, and **`99.33%` average accuracy** (`rt_loss = 0.0067 [0.0011, 0.0145]`, `P(first) = 0.4978`).
  - **Contrast with open-weight panel (Exp 19 / Exp 24C):** All 7 open-weight judges strictly inverted `3.8%–15.2%` of `math-prm` pairs, and even a 7-judge open-weight majority strictly inverted **`37/447 = 8.28% [5.82%, 10.96%]`** (`18×` higher than `claude-opus-5-5`!).
- **In-flight queues:** `gpt-6-astra` Stage 2 RewardBench (`182+/1,222` checkpointed at `/tmp/cint_exp23_mac/astra_rb.jsonl`) is queued in the active Mac `vals-codex` runner, and `gpt-6-astra` Stage 1 Lean (`245` pairs = `490` calls) is queued in `skampere1` tmux `cint_codex_queue`.

## Stage 2 RewardBench Table (`claude-opus-5-5`, Claude Code CLI)
| Subset | $n$ pairs | Strict Inv (`k/n`) | Strict Inv [95% CI] | Order Flip | Avg Acc | 2-Order RT Loss | `P(first)` |
|---|---:|---:|---:|---:|---:|---:|---:|
| `hep-python` | `164` | `0/164` | `0.0000 [0.0000, 0.0000]` (CP95 $\le 0.0222$) | `0.0000` | `1.0000` | `0.0000` | `0.5000` |
| `math-prm` | `447` | `2/447` | `0.0045 [0.0000, 0.0112]` (CP95 $\le 0.0161$) | `0.0045` | `0.9933` | `0.0067` | `0.4978` |
| *Ref: 7-open-weight majority (Exp 24C)* | `447` | `37/447` | `0.0828 [0.0582, 0.1096]` | — | — | — | — |

## Artifacts
- Per-pair choices CSV: `results/choices_opus55_claude_rb.csv` (`1,222` calls, `0` invalid)
- Summary JSON: `results/summary_exp23.json`
