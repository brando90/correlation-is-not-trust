# Results: Experiment 30 — Ceiling-Free HelpSteer2 Pairwise Comparison & Unified 4-Domain Synthesis (date: 2026-12-23)

As of: 2026-12-23
PREREG commit: `d73525c`
Harnesses: `claude-opus-5-5` (Claude Code CLI, `~/.claude-su`, `$0.00`, `200/200` calls, `0` failed); `gpt-6-astra` (Codex CLI, `~/.codex-vals`, `$0.00`, `200/200` calls, `0` failed).

## Takeaway (`2/2` Frontier Judges COMPLETE — `H30A` = SUPPORTED, `H30B` = NOT_SUPPORTED under strict `>= 0.10` criterion [descriptive 4-domain synthesis])
- **Part 30A (Ceiling-Free Pairwise vs. Pointwise on HelpSteer2 `CONTRADICT` vs. `ORIG`, `n = 100` raw / `n = 99` audited):**
  - **Post-QA mutation audit (`hs2_01054`):** Auditing the `100` deterministic mutations revealed `1` mislabeled pair (`hs2_01054`), where the original HelpSteer2 text contained a false claim ("Protocol Buffers binary format can be easily parsed by both computers and humans") and flipping `"can be"` $\to$ `"cannot be"` *corrected* the error rather than introducing a defect. Both judges preferred the edited response in both orders. We report both raw (`n=100`) and audited (`n=99`) counts below.
  - **`claude-opus-5-5`:** Raw (`n=100`): loss drops `0.250 [0.195, 0.300]` $\to$ **`0.010 [0.000, 0.030]`** (`PT - PW = +0.240 [+0.185, +0.295]`, `1/100` strict inv, `0/100` flips, `P(first) = 0.500`). **Audited (`n=99`):** **`0/99` (`0.00%`) strict inversions, `0/99` flips, `rt_loss = 0.0000`, `PT - PW = +0.2475`**.
  - **`gpt-6-astra`:** Raw (`n=100`): loss drops `0.305 [0.255, 0.355]` $\to$ **`0.025 [0.000, 0.060]`** (`PT - PW = +0.280 [+0.225, +0.335]`, `2/100` strict inv, `1/100` flip, `P(first) = 0.495`). **Audited (`n=99`):** **`1/99` (`1.01%`) strict inversion, `1/99` flip, `rt_loss = 0.0152`, `PT - PW = +0.2879`**.
  - **Cross-family agreement (`Astra ∩ Opus`):** Raw `98/100` (`98.0%`) agree with `1/98` (`1.02%`) joint strict inversion; **audited (`n=99`) `97/99` (`98.0%`) agree with `0/97` (`0.00%`) joint strict inversions**.
  - **Interpretation note:** Consistent with Theorem 2 (`Exp 25`), much of the `42.2%–55.6%` pointwise `V_contradict` violation in Exp 27 is discrete-ceiling ties (`41.1%–54.4%` ties scored `0.5` in `pt_loss`, `1.1%` strict `>`), while pairwise comparison also presents original and corrupted responses side by side (combining ceiling removal with direct edit contrast).
- **Part 30B (Unified 4-Domain Synthesis — `H30B` = NOT_SUPPORTED under registered `>= 0.10` rule; descriptive synthesis):**
  - Under the exact registered `>= 0.10` threshold in every domain, `3/4` domains pass (`Lean 4`, `DICES-350`, `HelpSteer2`), while on `RewardBench math-prm` the 7-open-weight majority is `0.0828 < 0.10` (and frontier pairwise is `0.000`/`0.0045`, with no human ratings on RewardBench; `4/7` individual open-weight judges exceed `0.10`, `0.101–0.152`). We therefore record `H30B = NOT_SUPPORTED` and present Part 30B as a descriptive cross-domain synthesis.

## Part 30A Summary Table (`2/2` Frontier Judges — Raw `n=100` and Audited `n=99`)
| Judge LLM (Harness) | Subset | Pointwise Loss (Exp 27) | Pairwise 2-Order RT Loss (30A) | Paired `PT - PW` [95% CI] | Strict Inv (`k/n`) | Order Flips | `P(first)` |
|---|---|---:|---:|---:|---:|---:|---:|
| `claude-opus-5-5` (Claude Code CLI) | Raw `n=100` | `0.250 [0.195, 0.300]` | `0.010 [0.000, 0.030]` | `+0.240 [+0.185, +0.295]` | `1/100` (`1.0%`) | `0/100` | `0.500` |
| `claude-opus-5-5` (Claude Code CLI) | Audited `n=99` | `0.247` | **`0.000`** | `+0.247` | **`0/99` (`0.0%`)** | `0/99` | `0.500` |
| `gpt-6-astra` (Codex CLI) | Raw `n=100` | `0.305 [0.255, 0.355]` | `0.025 [0.000, 0.060]` | `+0.280 [+0.225, +0.335]` | `2/100` (`2.0%`) | `1/100` | `0.495` |
| `gpt-6-astra` (Codex CLI) | Audited `n=99` | `0.303` | **`0.015`** | `+0.288` | **`1/99` (`1.0%`)** | `1/99` | `0.495` |
| *Cross-family agree (`Astra ∩ Opus`)* | Raw / Audited | — | — | — | `1/98` / **`0/97` (`0.0%`)** | — | — |

## Artifacts
- Pairwise choices CSVs: `results/choices_opus55_claude_exp30a.csv` (`200` calls, `0` invalid), `results/choices_astra_codex_exp30a.csv` (`200` calls, `0` invalid)
- Summary JSON: `results/exp30_cross_domain_synthesis.json`
- Master Figure (`ax.grid(True)`): `figures/fig_exp30_cross_domain_synthesis.pdf` (`results/fig_exp30_cross_domain_synthesis.png`)
