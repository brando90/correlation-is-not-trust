# Results: Experiment 31 — Zero-Synthetic-Mutation Natural HelpSteer2 Pairs (date: 2026-12-25)

As of: 2026-12-25
PREREG commit: `e7d2c68` (committed before any Exp 31 judge calls)
Harnesses: `claude-opus-5-5` (Claude Code CLI, `~/.claude-su`, `$0.00`, `332/348` PT valid = `95.4%` [`2` unique `4`-item batches refused in each ordering = `4` batch calls / `16` rows], `172/174` PW valid = `98.9%` [`1` prompt `hs2val_0237_0236` safety-refused], `n = 82` complete pairs); `gpt-6-astra` (Codex CLI, `~/.codex-vals`, `$0.00`, `348/348` PT valid + `174/174` PW valid = `100.0%`, `n = 87` complete pairs).
Part 31B status: Open-weight SNAP vLLM expansion deferred (GPU 2 occupied at `60.4 GiB` during run).
Protocol deviations disclosed (post-QA audit): (1) Exp 31A used a paraphrased `0–4` rubric (`4->0` anchors, `4`-item batches) rather than verbatim Exp 27 `RUBRIC_HS2` (`0->4` anchors, `5`-item mixed batches), transferring Exp 27's train-only ordinal calibrator across rubrics; (2) `NAT_R1` concatenated `87` high-rated then `87` low-rated responses (`43/44` single-label batches rather than mixed batches); (3) the pairwise prompt retained Exp 30A's numbers/polarity attention hint.

## Takeaway (`2/2` Frontier Judges COMPLETE — `H31A-natural-monotone` = SUPPORTED, `H31A-natural-pw-beats-pt` = NOT_SUPPORTED)
- **Zero-synthetic-mutation natural pairs (`n = 87` exhaustive official `nvidia/HelpSteer2` `validation` prompts with `correctness == 4` vs `correctness <= 1`, `Δ_human >= 3`, `0` prompt overlap with Exp 27 train, longer-response count balanced `44/43`):**
  - **Both frontier judges strongly beat `CONST_train` on held-out human strictly proper scoring rules (`RPS`, `CE`) and distribution distance (`TVD`, *not* proper), calibrated via Exp 27 train-only `fit_ce_ordinal`:**
    - `claude-opus-5-5` (`n = 82` prompts, `164` responses): `RPS = 0.1848 [0.1674, 0.2033]` (`ΔRPS = -0.0667 [-0.0855, -0.0465]` vs `CONST_train = 0.2515`), `CE = 1.3818 [1.2931, 1.4761]` (`ΔCE = -0.2276 [-0.3129, -0.1387]`), `TVD = 0.7050 [0.6842, 0.7258]` (`ΔTVD = -0.0950 [-0.1144, -0.0738]`, *not* proper), `Spearman = 0.6219`.
    - `gpt-6-astra` (`n = 87` prompts, `174` responses): `RPS = 0.2038 [0.1878, 0.2211]` (`ΔRPS = -0.0496 [-0.0673, -0.0321]` vs `CONST_train = 0.2534`), `CE = 1.4391 [1.3636, 1.5161]` (`ΔCE = -0.1703 [-0.2436, -0.0937]`), `TVD = 0.7322 [0.7134, 0.7496]` (`ΔTVD = -0.0678 [-0.0857, -0.0501]`, *not* proper), `Spearman = 0.5628`.
  - **`H31A-natural-monotone` = SUPPORTED on BOTH judges (ZERO synthetic edits):**
    - `claude-opus-5-5`: `V_nat_ge = 24.4% [14.6%, 34.1%]` (`20/82`: `15` ties + `5/82 = 6.1% [1.2%, 12.2%]` strict `>` inversions) and `V_ord = 12.2% [7.3%, 17.7%]` (`20/164` item flips).
    - `gpt-6-astra`: `V_nat_ge = 32.2% [21.8%, 42.5%]` (`28/87`: `20` ties + `8/87 = 9.2% [3.4%, 16.1%]` strict `>` inversions) and `V_ord = 9.8% [5.7%, 14.9%]` (`17/174` item flips). (Matched `n = 82` subset excluding Opus's `5` refused pairs: Astra `V_nat_ge = 26/82 = 31.7%`, `V_nat_gt = 8/82 = 9.8%`, `pt_loss = 0.2073`, `pw_rt_loss = 0.1951` — verdicts unchanged.)
  - **`H31A-natural-pw-beats-pt` = NOT_SUPPORTED (inconclusive / non-detection; critical contrast with Exp 30A):**
    - Unlike synthetic single-sentence contradiction edits (Exp 30A, where side-by-side edit contrast cut loss `0.250 -> 0.010` / `0.305 -> 0.025`), on **unedited natural pairs** two-order forced-choice pairwise comparison shows **no statistically significant reduction** over pointwise `0–4` scoring (95% CIs cross `0`, so this is non-detection rather than proof of zero benefit):
      - `claude-opus-5-5`: `pt_loss = 0.1524 [0.0915, 0.2195]` vs `pw_rt_loss = 0.1646 [0.0976, 0.2439]` (`PT - PW = -0.0122 [-0.0610, +0.0305]`), with `11/82 = 13.4% [6.1%, 20.7%]` strict pairwise inversions (`CP95 [6.9%, 22.7%]`) and `5/82 = 6.1%` order flips.
      - `gpt-6-astra`: `pt_loss = 0.2069 [0.1437, 0.2759]` vs `pw_rt_loss = 0.1954 [0.1207, 0.2816]` (`PT - PW = +0.0115 [-0.0517, +0.0747]`), with `16/87 = 18.4% [10.3%, 26.4%]` strict pairwise inversions (`CP95 [10.9%, 28.1%]`) and `2/87 = 2.3%` order flips.
    - **Cross-family pairwise agreement (`Astra ∩ Opus`, `n = 86` common pairs):** Both judges agree across both presentation orders on `76/86 = 88.4%` of pairs, yet **jointly disagree with HelpSteer2 human correctness labels on `10/76 = 13.2%` (`CP95 [6.5%, 22.9%]`)** — a gap that cannot separate shared frontier judge errors from human annotation noise (`H2`) without independent adjudication.

## Summary Table (`2/2` Frontier Judges, Proper Scores Before Correlations)
| Judge LLM (Harness) | $n$ pairs | Human `RPS` (`ΔRPS` vs `CONST`) | `CE` (`ΔCE` vs `CONST`) | `TVD` (not proper; `ΔTVD`) | `Spearman` | `V_nat_ge` (`k/n`) | `V_nat_gt` (`k/n`) | `V_ord` | `pt_loss` | `pw_rt_loss` (`PT - PW`) | PW Strict Inv (`k/n`) | PW Flips |
|---|---:|---|---|---|---|---:|---:|---:|---:|---|---:|---:|
| `claude-opus-5-5` (Claude Code CLI) | `82` | `0.1848` (`-0.0667 [-0.0855, -0.0465]`) | `1.3818` (`-0.2276 [-0.3129, -0.1387]`) | `0.7050` (`-0.0950 [-0.1144, -0.0738]`) | `0.6219` | `0.244` (`20/82`) | `0.061` (`5/82`) | `0.122` | `0.152` | `0.165` (`-0.012 [-0.061, +0.030]`) | `0.134` (`11/82`) | `0.061` (`5/82`) |
| `gpt-6-astra` (Codex CLI) | `87` | `0.2038` (`-0.0496 [-0.0673, -0.0321]`) | `1.4391` (`-0.1703 [-0.2436, -0.0937]`) | `0.7322` (`-0.0678 [-0.0857, -0.0501]`) | `0.5628` | `0.322` (`28/87`) | `0.092` (`8/87`) | `0.098` | `0.207` | `0.195` (`+0.011 [-0.052, +0.075]`) | `0.184` (`16/87`) | `0.023` (`2/87`) |
| *Cross-family agree (`Astra ∩ Opus`)* | `76/86` (`88.4%`) | — | — | — | — | — | — | — | — | — | `0.132` (`10/76`, CP95 `[6.5%, 22.9%]`) | — |

## Artifacts
- Manifest: `results/manifest_exp31a.json`
- Score & choice CSVs: `results/scores_opus55_claude_exp31a_pt.csv`, `results/choices_opus55_claude_exp31a_pw.csv`, `results/scores_astra_codex_exp31a_pt.csv`, `results/choices_astra_codex_exp31a_pw.csv`
- Summary JSON: `results/summary_exp31.json`
- Figure (`ax.grid(True)`): `figures/fig_exp31_natural_pairs.pdf` (`results/fig_exp31_natural_pairs.png`)
