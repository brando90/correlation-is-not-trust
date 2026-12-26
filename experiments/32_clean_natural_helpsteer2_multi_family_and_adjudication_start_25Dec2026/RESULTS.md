# Results: Experiment 32 — Clean Mixed-Batch Natural HelpSteer2, Direct-API Multi-Family Open-Weight Judges (T=0), and Selected Disagreements (date: 2026-12-25)

**12-25-2026 update.** [Experiment 38](../38_independent_preference_check_start_25Dec2026/RESULTS.md) found all ten disputed pairs and ten controls in a separate human preference release. All 20 support the higher-rated answer. The earlier interpretations are unverified. Keep the original labels.

As of: 2026-12-25
PREREG commit: `68ca04b` (committed before any Exp 32 judge calls)
Harnesses (`$0.00` extra spend):
- **Part 32A (Frontier CLI, clean mixed-batch verbatim Exp 27 `RUBRIC_HS2`, `0/35` single-label batches):** `claude-opus-5-5` (Claude Code CLI, `~/.claude-su`, `66/70` batches = `328/348` rows, `n = 78` complete pairs; `2` sensitive 5-item batches refused in each ordering); `gpt-6-astra` (Codex CLI, `~/.codex-vals`, `70/70` batches = `348/348` rows, `n = 87` complete pairs).
- **Part 32B (Direct Stateless OpenAI-Compatible `vLLM` API, `temperature=0.0, seed=20261225`, ZERO CLI wrapper, SNAP `skampere2` H200 GPU 2):** `google/gemma-3-27b-it` (`1,122/1,122`), `Qwen/Qwen2.5-7B-Instruct` (`1,122/1,122`), `meta-llama/Llama-3.1-8B-Instruct` (`1,122/1,122`), `mistralai/Mistral-7B-Instruct-v0.3` (`1,102/1,122`). *Disclosed model substitution:* `meta-llama/Llama-3.3-70B-Instruct` exceeded single-H200 free VRAM (`138 GiB`) in bf16; substituted cached `meta-llama/Llama-3.1-8B-Instruct` (same Meta family, not Llama 4) plus `mistralai/Mistral-7B-Instruct-v0.3`, giving **4 distinct open-weight families + 2 frontier families = 6 labs/families total**.

**Correction as of 12-25-2026.** The saved review covers ten selected disagreements. The promised ten controls, blinding and identity of an independent adjudicator are undocumented. Treat these categories as exploratory. The primary analysis in Experiment 34 retains all original labels.

## Historical takeaway (`H32A-clean-mixed-monotone` = SUPPORTED, `H32B-direct-api-open-weight` = SUPPORTED [`3/4`], `H32C-adjudication` = `5/10` `H2` Human Errors / `2/10` Shared Frontier Errors / `3/10` Ambiguous; `pytest` `2/2` PASS)
1. **Part 32A — Eliminating all 3 Exp 31A protocol deviations confirms (and slightly strengthens) natural-pair violations:** Under verbatim Exp 27 `RUBRIC_HS2` (`0->4`, 5-item strictly mixed-label batches, same-rubric calibration), both frontier judges strongly beat `CONST_train` on held-out `RPS` and `CE` (`ΔRPS = -0.0707 [-0.0916, -0.0493]` Opus, `-0.0459 [-0.0650, -0.0263]` Astra), yet incur `V_nat_ge = 24.4% [15.4%, 34.6%]` (`19/78`, `6.4%` strict `>`) and `36.8% [27.6%, 47.1%]` (`32/87`, `13.8%` strict `>`; matched `n=78` Astra `37.2%` / `14.1%`) with `V_ord = 11.5%` / `13.2%`.
2. **Part 32B — Direct stateless `vLLM` API (`temperature=0.0`, `V_rep = 0.000`) proves violations are NOT CLI-wrapper or sampling-temperature artifacts:** Across 4 distinct open-weight families, `3/4` (`Gemma-3-27B`, `Qwen2.5-7B`, `Llama-3.1-8B`) strictly beat `CONST_train` on held-out `RPS` (`ΔRPS = -0.0210`, `-0.0202`, `-0.0108`, all 95% CIs `< 0`) with **`V_rep = 0.000`** (zero repeat noise!), yet still violate `V_contradict` (`42.7%–54.5%`), `V_nat_ge` (`42.5%–59.8%`, strict `>` `11.5%–27.6%`), and exhibit massive deterministic batch-order flips (`V_ord = 22.0%–44.0%` on Exp 27; `42.0%–65.5%` on natural pairs) plus `11.5%–17.2%` neutral pairwise strict inversions!
3. **Part 32C — Claim-by-claim adjudication of all `10/76` Exp 31A joint frontier disagreements separates `H2` human noise from shared judge error:**
   - **`5/10` (`50%`) are confirmed `HelpSteer2` human label errors (`H2`):** human raters awarded `4/4` factual correctness to fabricated research papers (`hs2val_0954_0955`: fake `Chen et al. 2020/2021/2022`), a nonexistent VR framework (`hs2val_0503_0502`: `"Appetite"`), sedimentary rocks misclassified as metamorphic (`hs2val_0757_0756`), wrong-city/nonexistent Rogers AR breweries (`hs2val_0596_0597`), and a fake Excel `#overflow` fix (`hs2val_0273_0272`), while rating accurate/honest responses `1/4`.
   - **`2/10` (`20%`) are confirmed shared frontier judge errors:** both `gpt-6-astra` and `claude-opus-5-5` exhibited shared politeness/formality bias on `hs2val_0852_0853` (`"make it sound more rude"`) and `hs2val_0615_0614` (`"humor, slang... YouTube"`), preferring polite/textbook responses that disobeyed explicit prompt instructions.
   - **`3/10` (`30%`) are genuinely ambiguous/subjective ties** (`hs2val_0341_0340`, `hs2val_0486_0487`, `hs2val_1031_1030`).
   - **Audited natural-pair strict-inversion rates (excluding the `5` confirmed `H2` human errors / excluding both `5` `H2` + `3` ambiguous):** `claude-opus-5-5` retains `6/81 = 7.4%` (`CP95 [2.8%, 15.4%]`) / `3/78 = 3.8%` (`[0.8%, 10.8%]`); `gpt-6-astra` retains `11/82 = 13.4%` (`[6.9%, 22.7%]`) / `8/79 = 10.1%` (`[4.5%, 19.0%]`); joint agreement retains `5/71 = 7.0%` / `2/68 = 2.9%` confirmed shared frontier errors.

## Summary Table (`6` Model Families on Clean Mixed-Batch Natural HelpSteer2; Proper Scores First)
| Judge LLM (Harness) | $n$ | `RPS` (`ΔRPS` vs `CONST_train`) | `CE` | `TVD` (not proper) | `Spearman` | `V_nat_ge` (`k/n`) | `V_nat_gt` | `V_ord` | `V_rep` (Exp 27) | `V_contradict` (Exp 27) | PW Strict Inv |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `claude-opus-5-5` (Claude CLI) | `78` | `0.1832` (`-0.0707 [-0.0916, -0.0493]`) | `1.3659` | `0.6989` | `0.6271` | `0.244` (`19/78`) | `0.064` | `0.115` | `0.150` | `0.422` (`38/90`) | `0.128` raw / `0.038` clean |
| `gpt-6-astra` (Codex CLI) | `87` | `0.2075` (`-0.0459 [-0.0650, -0.0263]`) | `1.4528` | `0.7282` | `0.4984` | `0.368` (`32/87`) | `0.138` | `0.132` | `0.070` | `0.556` (`50/90`) | `0.184` raw / `0.101` clean |
| `google/gemma-3-27b-it` (`vLLM T=0`) | `87` | `0.2191` (`-0.0343 [-0.0535, -0.0158]`) | `1.5082` | `0.7431` | `0.4794` | `0.425` (`37/87`) | `0.115` | `0.420` | **`0.000`** | `0.545` (`54/99`) | `0.126` (`11/87`) |
| `Qwen/Qwen2.5-7B-Instruct` (`vLLM T=0`) | `87` | `0.2474` (`-0.0061 [-0.0173, +0.0052]`)* | `1.6075` | `0.7887` | `0.2538` | `0.540` (`47/87`) | `0.276` | `0.655` | **`0.000`** | `0.427` (`41/96`) | `0.115` (`10/87`) |
| `meta-llama/Llama-3.1-8B-Instruct` (`vLLM T=0`) | `87` | `0.2399` (`-0.0136 [-0.0254, -0.0013]`) | `1.5769` | `0.7798` | `0.3024` | `0.598` (`52/87`) | `0.172` | `0.454` | **`0.000`** | `0.532` (`50/94`) | `0.172` (`15/87`) |
| `mistralai/Mistral-7B-Instruct-v0.3` (`vLLM T=0`) | `82` | `0.2502` (`-0.0041 [-0.0108, +0.0025]`) | `1.5963` | `0.7939` | `0.1773` | `0.646` (`53/82`) | `0.195` | `0.470` | `0.042` | `0.795` (`66/83`) | `0.159` (`13/82`) |

*\*`Qwen2.5-7B-Instruct` beats `CONST_train` on Exp 27 test (`ΔRPS = -0.0202 [-0.0294, -0.0112]`) while on Exp 32 natural pairs its 95% CI slightly overlaps 0 (`-0.0061 [-0.0173, +0.0052]`).*

## Artifacts
- `results/manifest_exp32.json`, `results/summary_exp32.json`, `results/adjudication_exp32c.json`
- Frontier 32A CSVs: `results/scores_opus55_claude_exp32a_pt.csv`, `results/scores_astra_codex_exp32a_pt.csv`
- Open-weight 32B `vLLM T=0` CSVs (12 files): `results/{scores,choices}_{gemma3_27b,qwen25_7b,llama31_8b,mistral7b_v03}_*.csv`
- Figure (`ax.grid(True)`): `figures/fig_exp32_multi_family_and_adjudication.pdf` (`results/fig_exp32_multi_family_and_adjudication.png`)
