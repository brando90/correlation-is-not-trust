# PREREG: Experiment 54 — Deployment-Level Leaderboard Ranking Reversals (Chatbot Arena 140k) & Objective Verifiable Ground-Truth Audit (RewardBench) (date: 2026-12-27)

Date: 2026-12-27
Status: Committed BEFORE any Experiment 54 model call.

## 1. Scientific Rationale
The Dec 26 `ICML_READINESS.md` review identified two remaining scientific gaps:
1. **Deployment-level harm:** *"The switch rate measures inconsistency at the decision level, without demonstrating a ranking reversal or harm of a given magnitude in deployment."*
2. **Objective ground truth:** *"Independent factual adjudication remains absent"* — human-preference benchmarks can suffer rater subjectivity or shared-annotator confounds.

Experiment 54 addresses both directly across **4 distinct strong native-`bfloat16` model families** (`google/gemma-3-27b-it`, `meta-llama/Llama-3.1-8B-Instruct`, `Qwen/Qwen2.5-7B-Instruct`, `mistralai/Mistral-7B-Instruct-v0.3`) on SNAP `skampere2` H200 (`vLLM 0.21.0`, `T=0`, `enforce_eager=True`, `$0.00` extra spend).

## 2. Part 54A: Real Deployment Leaderboard Ranking Reversals (`lmarena-ai/arena-human-preference-140k`)
- **Cohort (`seed = 2026122754`):** Filter `arena-human-preference-140k` (`train`) to English (`language == "en"`), single-turn (1 user + 1 assistant message per side), non-tie human winners (`winner in {"model_a", "model_b"}`), with prompt + both responses `<= 4500` chars total. Select the **top `K = 8` models** with the highest total head-to-head battle count among the top-8 subgraph, and deterministically sample **`N = 1,000` real unseen battles** among those `K = 8` models. Raw conversation text stays strictly off-repo (`/tmp/cint_exp54/`); only battle IDs, model names, lengths, and human winner enter `results/arena_labels.csv`.
- **Protocol (`5,000` calls/model, zero parse retries):** For each battle, run full greedy generation (`T=0, max_tokens=16, logprobs=20`, strict bare `A`/`B` parser) across all **4 crossed `(response_order ∈ {0,1} × field_labels ∈ {AB,BA})` layouts + 1 identical repeat of `(0, AB)`**.
- **Deployment Metrics (`B = 10,000` battle-cluster bootstrap 95% CIs, `seed = 2026122754`):**
  1. **Individual & 2-order switch rates:** Generated label-exchange switch rate minus identical repeat rate (single-call AND after 2-order response-swap combining!).
  2. **System-Level Bradley-Terry Elo Leaderboard Harm:** Fit exact MLE Bradley-Terry ratings (scaled to Elo: `1000 + 400/ln(10) * beta_m`, centered at mean `1000`, L2 ridge `1e-4` for strict finiteness) across the `K = 8` real LLMs under:
     - Layout `L_AB` (original labels) vs. Layout `L_BA` (pure label swap holding text & order fixed): report **mean $|\Delta\mathrm{Elo}|$**, **max $|\Delta\mathrm{Elo}|$**, **pairwise rank inversions out of $\binom{8}{2}=28$ model pairs**, **Kendall's $\tau$ between `L_AB` and `L_BA` leaderboards**, and **#1 ranked model flip**.
     - Also compare `1`-call, `2`-order combined, and `4`-way `(order × label)` symmetrized leaderboards against the **true human Arena Bradley-Terry leaderboard** (Kendall's $\tau$, Elo MAE, and battle-level human agreement).
- **Verdict Rule (`H54A-leaderboard-harm`):**
  - **SUPPORTED:** On `>= 3/4` model families, generated label-exchange switch excess exceeds `10.0` pp (95% CI lower bound `> 10.0` pp) AND on `>= 2/4` families pure label swapping (`L_AB` vs. `L_BA`) induces a statistically significant Bradley-Terry leaderboard shift (95% bootstrap CI lower bound of mean $|\Delta\mathrm{Elo}| > 5.0$ Elo points OR `>= 1` pairwise rank inversion with 95% CI `> 0`), while `4`-way symmetrization eliminates label-induced Elo drift (`0.0` identically).

## 3. Part 54B: Verifiable Objective Ground Truth (`allenai/reward-bench` `math-prm` + `hep-python`)
- **Cohort:** All `n = 447` `math-prm` + `n = 164` `hep-python` = **`611` verifiable objective pairs** from `allenai/reward-bench` (`filtered` split; zero human subjectivity, zero shared-rater confound).
- **Protocol (`3,055` calls/model, zero parse retries):** Exact same 4 crossed `(response_order × field_labels)` layouts + 1 identical repeat under greedy full generation (`T=0, max_tokens=16, logprobs=20`, strict bare `A`/`B` parser).
- **Metrics (`B = 10,000` pair-cluster bootstrap 95% CIs + CP95 bounds):**
  - Excess label-exchange switch rate over repeats (separately for `math-prm`, `hep-python`, and combined `611` pairs),
  - Strict inversion rate (choosing the objectively wrong proof/code across all 4 layouts),
  - Objective accuracy under `1`-call, `2`-order combined, and `4`-way `(order × label)` symmetrization.
- **Verdict Rule (`H54B-objective-truth`):**
  - **SUPPORTED:** On `>= 3/4` model families, excess generated label-exchange switches on objective verifiable pairs (`n=611`) exceed `5.0` pp (95% CI lower bound `> 5.0` pp) AND `math-prm` strict inversions are nonzero (95% CI lower bound `> 0`).

## 4. Verification & Reproducibility
- Independent second implementation (`crosscheck_exp54.py`) verifying Bradley-Terry Elo, switch rates, and accuracy within `1e-6`.
- Automated `pytest -q tests/test_exp54.py`.
