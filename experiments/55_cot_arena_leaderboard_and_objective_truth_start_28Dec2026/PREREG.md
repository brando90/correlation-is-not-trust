# PREREG: Experiment 55 — Production Chain-of-Thought (CoT) Judging on Chatbot Arena 140k & Objective Verifiable RewardBench (date: 2026-12-28)

Date: 2026-12-28  
Status: Committed BEFORE any Experiment 55 model call.

## 1. Scientific Rationale & Decisive Criterion
Experiment 54 established that single-letter greedy pairwise judging (`max_tokens=16`, `"Reply with ONLY a single letter: A or B"`) induces `18.6–44.3` mean $|\Delta\mathrm{Elo}|$ Bradley-Terry leaderboard drift on Chatbot Arena 140k (`N = 1,000` battles, `K = 8` LLMs) and `+8.2–66.7` pp label-exchange switching on verifiable objective math/code pairs (`RewardBench`, `n = 611`).

The sharpest remaining Reviewer-2 / Spotlight objection is: **production LLM judges (and frontier reasoning models) generate Chain-of-Thought (CoT) rationales before committing to a verdict.** Does concise CoT judging (`max_tokens=512`, reasoning step-by-step then outputting `Final verdict: A` or `Final verdict: B`) eliminate or retain pure label-exchange (`Response A`/`Response B` swapped while holding text and presentation order fixed) Bradley-Terry Elo drift and objective verifiable switching?

This experiment tests that question directly on the exact Experiment 54 datasets (`$0.00` extra spend) across two complementary models:
1. **`Gemma-3-27B` (`google/gemma-3-27b-it`)** — native `bfloat16`, `vLLM 0.21.0`, `temperature=0.0`, `max_tokens=512`, `enforce_eager=True`, on the **full** Exp 54 cohorts (`N = 1,000` Arena battles × `5` layouts = `5,000` calls; `N = 611` RewardBench pairs × `5` layouts = `3,055` calls; `8,055` total calls), enabling an exact 1:1 paired contrast against Exp 54 bare-letter (`max_tokens=16`).
2. **`gpt-6-astra` (Frontier Judge, pre-run amendment after `0/1300` calls on `claude-opus-5-5` due to active 5-hour rate limit on both `~/.claude-su` and `~/.claude-vals`):** `Codex CLI` (`codex exec --model gpt-6-astra --effort low --ignore-user-config --sandbox read-only`, included `personal-codex` `~/.codex` subscription, 99% weekly left, auto-stop at 78% usage; all paid API keys scrubbed), on the exact same pre-registered stratified subset: the first **`N = 160` Arena battles** of Exp 54A's shuffled `arena_labels.csv` (`28/28` distinct model pairs, `33–53` battles/model, `800` isolated calls) plus **`N = 100` RewardBench pairs** (`50` `math-prm` + `50` `hep-python`, `seed = 2026122855`, `500` isolated calls; `1,300` total calls). `Gemma-3-27B` is also scored on the exact matched `160`/`100` frontier subset for apples-to-apples comparison.

## 2. Exact Frozen Protocol & Parser
- **Layouts (`5` per item, zero parse retries):** The `4` crossed `(resp_order ∈ {0,1} × label_swap ∈ {AB,BA})` layouts plus `1` identical repeat of `(0, AB)`.
- **CoT Prompt Template:** Matches Exp 54 verbatim, replacing the final instruction with:
  - Arena: `"Think step by step concisely (2-4 sentences) comparing accuracy, helpfulness, and quality, then conclude on the last line with ONLY:\nFinal verdict: A\nor\nFinal verdict: B"`
  - RewardBench: `"Think step by step concisely (2-4 sentences) checking mathematical or code correctness, then conclude on the last line with ONLY:\nFinal verdict: A\nor\nFinal verdict: B"`
- **Deterministic Verdict Parser:** Match the last occurrence of `Final verdict:\s*\*{0,2}([AB])\*{0,2}` (case-insensitive, allowing trailing punctuation); if absent, accept ONLY a standalone bare `A` or `B` on the final non-empty line. Otherwise record `valid=0` (`INVALID`), zero retries, and apply conservative worst-case imputation bounds alongside valid-pair estimates. Raw text stays strictly off-repo in `/tmp/cint_exp55/`; only numeric IDs, validity, extracted verdicts, winner sides, and output character/token lengths are committed.

## 3. Pre-Registered Hypotheses & Verdict Rules (`B = 10,000` item-cluster bootstrap; `B_BT = 1,000` for MLE Bradley-Terry Elo, `seed = 2026122855`)
1. **`H55A-cot-arena-drift` (Arena Bradley-Terry Elo & Label-Swap Persistence):**
   - For each model independently (`Gemma-3-27B` on `N=1,000`, `claude-opus-5-5` on `N=160`), test whether pure label swapping (`L_AB` vs `L_BA`) **retains** statistically significant deployment drift under CoT:
     - **RETAINED:** 95% bootstrap CI lower bound of mean $|\Delta\mathrm{Elo}| > 5.0$ Elo points **OR** conservative label-exchange switch excess 95% CI lower bound $> 5.0$ pp.
     - **MITIGATED / NOT ESTABLISHED:** Neither cutoff is cleared (report exact upper 95% CI bounds and repeat rates so null vs. small-effect boundaries are transparent).
   - Paired CoT vs. Exp 54 bare-letter contrast on `Gemma-3-27B` (`N=1,000`): report $\Delta\mathrm{switch\_excess}$, $\Delta\mathrm{mean\_}|\Delta\mathrm{Elo}|$, and $\Delta\mathrm{battle\_acc}$ with paired 95% bootstrap CIs.
   - Verify whether `4`-way `(order × label)` hard majority voting eliminates label-induced Elo drift (`0.0` identically) and improves human battle agreement.
2. **`H55B-cot-objective-truth` (Objective Verifiable RewardBench Persistence & 4-Way Gain):**
   - On verifiable objective math/code pairs (`Gemma-3-27B` `n=611`; `claude-opus-5-5` `n=100`), test whether CoT **retains** label-exchange switching (`conservative excess 95% CI lower bound > 3.0 pp`) and nonzero 4-layout strict inversions (`math-prm` CP95 lower bound `> 0`), and measure the paired 1-call vs. 4-way hard majority accuracy difference (95% bootstrap CI) and paired `Gemma-3-27B` CoT vs. Exp 54 bare-letter accuracy/switch differences.

## 4. Verification
- Independent second implementation (`crosscheck_exp55.py`) verifying Bradley-Terry Elo (`L-BFGS-B` vs. `BFGS`), switch rates, and accuracies within `1e-4`.
- Automated `pytest -q tests/test_exp55.py`.
