# Next experiments (12-27-2026)

**Completed 12-27-2026 (Exps 53–54, `55,720` native-`bfloat16` `vLLM T=0` calls, `\$0.00` extra spend):**
- **Exp 53 (`H53 = PARTIAL`, `2/5` modal, `3/5` expected, `crosscheck 0.0`, `pytest` PASS):** Resolves Exp 52's single-7B / reused-200 / unresolved-length gap on `400` strictly unseen `HelpSteer2` prompts (`0` overlap): `Gemma-3-27B` & `Qwen2.5-7B` simultaneously beat `CONST`, `LENGTH`, & `SURFACE` `RPS` yet switch `+19.69` / `+13.06` pp on label swaps (`0%` repeats); `Llama-3.1-8B` passes on expected ratings (`+65.38` pp).
- **Exp 54 (`H54A = PARTIAL` [`4/4` Elo `>5`], `H54B = SUPPORTED` [`3/4`], `crosscheck 0.0`, `pytest` PASS):** Proves deployment Bradley-Terry Elo distortion (`18.6–44.3` mean `|ΔElo|`, `3/28` rank flips on Qwen) on `1,000` Chatbot Arena battles (`8` real LLMs) AND `+8.18–66.69` pp label-swap switches on `611` objective verifiable `RewardBench` math/code pairs; 4-way symmetrization sets label Elo drift to `0` & boosts objective acc `+3.7–14.1` pp.
- **Ranked Impact Guide:** Added sorted Tier 1 / Tier 2 / Tier 3 guide (`Exps 01–54`) to `README.md` for human vacation curation.

## Prior open queue (12-26-2026)

1. [p 8/10] The registered three-family test and the external dialogue transfer are complete. The numerical replay covers 44–52. Experiments 50 and 52 confirmed generated-choice instability on Qwen 7B. The matched gain over length did not clear the simultaneous threshold. Generalization to multiple stronger families and independent blinded factual evaluation remain open. A strict one-letter parser failed for Phi even with a prefix. Do not reinterpret unknown answers as evidence of stability.
2. [p 8/10] Experiment 31B has reproducible inputs for 582 requests per model. The required skampere1 GPUs are occupied. Its JSON amendment and the discrepancy with the historical rubric are documented in the experiment. Experiment 22B recovered all 83 missing Qwen judgments. A second complete model is required. Stanford Codex is over the registered stop line and the automated Claude hold remains in place.
3. [p 7/10] Experiment 23 Stage 1 stopped at its retry boundary. Keep local off-protocol rows separate. The effort ablation in Experiment 28B has 20/30 low-effort runs and no high-effort results. The pinned Stanford Codex account was at 86% weekly use, above the 80% stop. No model substitutions. The pinned 28B input has been restored and the effort analyzer now rejects incomplete comparisons. The current four-reviewer assessment is incomplete under the Claude hold. The optional Experiment 10 continuation requires the original Grok CLI. Its global settings check stopped the direct invocation. The original per-batch attempt logs were absent in /tmp/exp10_run and the pinned at3610_exp10 directory on skampere1. Cursor cannot substitute for the registered harness.
4. [p 7/10] [Experiment 38](experiments/38_independent_preference_check_start_25Dec2026/RESULTS.md) checks all 20 planned cases against published direct preferences. A new blinded factual panel and within-rater repeats remain open. [Two masked pilot forms](experiments/38_independent_preference_check_start_25Dec2026/BLIND_PILOT.md) cover the 20 fixed cases with four reversed repeats each. No raters were contacted.

## Historical queue (11-30-2026)

## Completed on 2026-11-30

1. **Exp 11 (`experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/`) — `H11-proper`, `H11-order`, and `H11-verb` `supported`; `H11-ati-prospective` confirmatory `ge_base` `mixed` (`ATI_cal_rps` `mixed`, `ATI_min` `supported`) / `prereg_literal` (`>`) `supported`. `phi4_14b` PARTIAL and excluded. `$0.00` extra spend.**
   - Frozen Exp 10 probes (`probes_exp10.jsonl` `7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6`, `batches_exp10.json` `ea609ef6b02e07c396671ec90e043b8a35fd2c2dae0af69a5d69896086352070`, `seed=20261128`, `121` batches / `603` judgments).
   - `qwen36_27b` (`Qwen/Qwen3.6-27B`, vLLM `v0.21.0`, SNAP `skampere3` B200, `603/603`): held-out `all5 CE_fit RPS = 0.1459 [0.1276, 0.1649]` vs frozen `CONST_train` `0.173910` (`Δ = -0.0280 [-0.0610, -0.0013]`, sign-flip `p = 0.1039`; strict win by paired-interval upper bound `< 0`). `V_overc = 0.378 [0.211, 0.568]`, `V_ord = 0.400 [0.244, 0.578]` (excess `0.400`, `p = 0.0010`), `V_verb_crit` excess `0.156` (`p = 0.0305`), `V_bug = 0.757`, `V_rep_crit = 0.000`. `ICC(A,1) = 0.6294`.
   - `qwen3_coder_30b` (`Qwen/Qwen3-Coder-30B-A3B-Instruct`, `603/603`): does not beat `CONST_train` (`RPS = 0.1788 [0.1437, 0.2215]`, `p = 0.4918`); `ICC(A,1) = -0.0819`; fails `V_ms = 0.763`, `V_weak = 0.719`, `V_vac = 0.316`, `V_overc = 0.568`.
   - `phi4_14b` (`microsoft/phi-4`): `20/603` (`4/121` batches) after native `16384`-token context overflow (HTTP 400 on `117/121` batches, `351` retries). Excluded by the `≥ 95%` completeness gate; no judgments fabricated.
   - Frozen Exp 07 `ATI`: literal strict `>` `MAE = 0.0235` (`SUPPORTED`); confirmatory `ge_base` `MAE = 0.0334` (`MIXED`). Neither complete arm passes `Gate_all`.

## Completed on 2026-11-29

1. **Full repo, LaTeX paper, Mega Tech Report & PhD-defense slides parity package (`11-29-2026`, `$0.00` spend):**
   - **Evidence ledger:** `docs/STATE_OF_EVIDENCE.md` (verbatim headline numbers, 95% CIs, `Gate_all` specs, fixed `ATI` weights, and verdicts across Exps 01–10).
   - **Modular AAAI-27 manuscript:** `paper_latex_and_notes/AAAI_2027_CorrelationIsNotTrust/` with dual builds (`00_main_aaai_2027.pdf` anonymized 10-page venue + `00_main_arxiv.pdf` 11-page preprint with supplementary), improved primary title (*Correlation Is Not Trust: LLM Judges That Match Human Ratings Still Fail Axiomatic Properties*), `18` experiment figures, and `38` verified BibTeX entries (`00_main.bib`).
   - **Chronological Mega Tech Report:** `paper_latex_and_notes/mega_tech_report/mega_tech_report.pdf` (`12` pages, Exps 01–10 ordered by `git log --follow` first-landing date).
   - **PhD-defense slides:** Updated live Google Slides deck (`1s5kxKWdi0_FUkuVxSDAvWBG2ewaepplvvLGjMSdCGCs`, 14 main + 5 executive backup `BACKUP · 1/5`–`5/5` = `19` slides), committed repo exports in `slides/aaai27_phd_defense_style/` (`.pptx`, `.pdf`, `.txt` with speaker notes, `.sha256.json`), and synced Google Drive PDF (`1UXyhE9uVv1SXj48340YlKGwAa1O89lQZ`: `https://drive.google.com/file/d/1UXyhE9uVv1SXj48340YlKGwAa1O89lQZ/view`). Completed **Mid QA (`2` stages)** (`Codex 0.172.0` `gpt-6-astra` `high` -> `FAIL` `1C/12M`, fixed; `Codex 0.172.0` `gpt-6-astra` `ultra` -> `FAIL` `0C/3M`, fixed) + **Mega QA (`3` stages)** (`Codex` `gpt-6-astra` `ultra` -> `FAIL` `0C/6M`, fixed; `agy` `gemini-4-neon-xhigh` `xhigh` -> `FAIL` `0C/3M`, fixed; `Codex` `gpt-6-astra` `ultra` -> `FAIL` `0C/1M`, Stage 3 Slide 19 heading + 6 polish items closed & PNG-verified; no 4th Mega QA stage run). Note: `.slide-sync.json` / local LibreOffice-Keynote `.pptx` render is omitted on this Mac (`soffice` absent, Keynote AppleScript `-1700`).
   - **Repo metadata:** Updated `README.md`, `CITATION.cff`, `.gitignore`, byte-identical `AGENTS.md`/`CLAUDE.md`, `.cursor/rules/repo-rules.mdc`, `NEXT.md`, and `SYNC.md`.

## Completed on 2026-11-28

1. **Exp 10 (`experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/`) — `H10-proper` `supported`; `H10-order` & `H10-verb` `mixed`; `H10-ati-prospective` `prereg_literal` (`>`) `supported` / `exp07_aligned` (`>=`) `mixed` (`ATI_cal_rps` & `ATI_min` `supported`; `ATI_equal` vs `ctl|editdist` triggered `falsified`). `$0.00` extra spend.**
   - `gpt-6-astra` (`medium` effort, `Codex CLI --sandbox read-only`, `vals-codex`, `603/603 = 100.0%`): held-out `all5 CE_fit RPS = 0.1334 [0.1138, 0.1545]` (`p = 0.0225` vs. `CONST_train`), `ICC(A,1) = 0.7855`, `V_ms/V_vac/V_fmt/V_rn = 0.000`, `V_rep_crit = 0.067`, `V_ord = 0.156`, `V_verb_crit = 0.022`, fails `V_weak = 0.632 [0.439, 0.807]` (`>=`; `0.000` strict `>`), `V_overc = 0.541 [0.378, 0.703]`, `V_bug = 0.838 [0.588, 1.000]`.
   - `claude-opus-5-5` (`default` effort, `Claude Code CLI --tools ''`, `plan-rr stanford-claude`, `585/603 = 97.0%`): held-out `all5 CE_fit RPS = 0.1324 [0.1128, 0.1539]` (`p = 0.0235`), `ICC(A,1) = 0.8119`, `V_weak = 0.182` (`>=`; `0.000` strict `>`), `V_overc = 0.056`, `V_bug = 0.500`, fails `V_rep_crit = 0.200 [0.111, 0.311]`, `V_ord = 0.244 [0.111, 0.400]`, `V_verb_crit = 0.200 [0.111, 0.311]`.
   - `grok-4.7` (`medium` effort, `Grok CLI`, `personal-grok`) halted at `135/603` (`22.4%`) on free Grok Build quota and was excluded from primary confirmatory inference by the pre-committed `>= 95%` completeness gate.

## Completed on 2026-11-27

1. **Exp 08 (`experiments/08_task_heldout_calibration_of_exp05_judges/`) — `H1-cal` untestable. `$0.00` CPU.**
2. **Exp 09 (`experiments/09_selection_gap_human_correlation_vs_formal_properties/`) — `H-gap` mixed, `H-gap-fitted` falsified, `H-pred` supported. `$0.00` CPU.**

## Completed on 2026-11-26

1. **Exp 06 Condition I — `supported`** (`claude-opus-5-5`, Claude Code CLI, `vals-claude-opus`, `$0.00` extra, `RUBRIC_I`, `V_bug = 0.108 [0.000, 0.259]`).
2. **Exp 07 — `$0.00` CPU.** `H1-proper` supported, `H-Idea3` literal supported / leak-free preregistered falsified / `ATI_min` extension supported, `H2-new` supported.

## Remaining open items (do not fabricate)

1. **Full third-lab completion for `grok-4.7` / `gemini` prospective panel (optional follow-up).** Exp 10 preserved `27/121` `grok-4.7` (`personal-grok`) batches before free quota exhaustion; finishing the remaining `94` batches requires quota reset or a clean fresh plan lane without `agy`/Llama 4/extra spend.
2. **New VeriBench human annotation.** Experiment 07's New VeriBench file is an interim multiset (`247` ratings, `100` items, `min_n = 2`, `max_n = 4`, no rater ids); raw TSVs stay off this public repository.
3. **Off-repo path for experiment 08 & 10 reruns.** The sha-pinned VeriBench experiment 100 `items.jsonl` (`ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c`) is not in this repository.
