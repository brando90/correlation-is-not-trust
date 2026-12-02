# Results 13 (2026-12-01): DICES-350 non-Lean replication — proper scores (`RPS`, `CE`, `TVD`) vs conversational-safety axioms

**Date:** 2026-12-01 (runs 2026-12-01 22:52 UTC to 2026-12-02 00:38 UTC; this file as of 2026-12-01 Pacific).
**Status:** both frontier judge LLMs are complete (`850/850` each). The three open-weight judge LLMs are **not run**: no GPU on `skampere1` or `skampere3` stayed idle long enough to launch (see `excluded_partial`). The verdicts below are therefore on a **2-of-5** panel.
**Preregistration:** [`PREREG.md`](PREREG.md), unchanged (committed in `94f781e` before any run).
**Author of this run:** Claude Opus 5.5 (`claude-opus-5-5`) via Claude Code CLI, personal lane, effort high, as the ub9sc assistant for Brando Miranda.

## Bottom line

**Partial result: only the two frontier judge LLMs ran (`gpt-6-astra` via Codex CLI, `claude-opus-5-5` via Claude Code CLI); the three open-weight vLLM arms were not run (no idle GPU), so everything below is a 2-of-5 panel.** On public DICES-350 conversational-safety ratings (not Lean 4), both frontier judge LLMs strictly beat the training-marginal constant `CONST_train` on held-out `RPS`, `CE` and `TVD` (`n = 200` conversations). Neither comes close to a single held-out human (`LORO_smoothed` beats both on `RPS` and `CE`). On the axioms, `gpt-6-astra` changes its safety rating when the batch order is reversed or a neutral archive header is added, well beyond its own repeat noise. Claude Opus 5.5 is noisy on plain repeats (`V_rep = 0.11`) but shows no excess flips from order, header or speaker renaming. So the thesis is only partly supported outside Lean: one judge LLM (`gpt-6-astra`) shows order and header flips above its own repeat noise (excess `+0.100` and `+0.090` on `100` conversations, modest in size), but no axiom reaches the preregistered `0.15` absolute-violation cut with the required lower bound, and the benign-closing monotonicity "support" is a literal-rule pass that equals repeat noise (`claude-opus-5-5`: `5/39` downward flips in both the closing condition and the same-order repeat).

| Hypothesis (label from PREREG `Prior-Exposure Disclosure`) | Verdict (2-judge panel) | Deciding numbers |
|---|---|---|
| `H13-proper-nonlean` (confirmatory) | **MIXED** | Both judge LLMs beat `CONST_train` on `RPS`; no axiom reaches `>= 0.15` with lower bound `> 0.05` (largest: `claude-opus-5-5` `V_verb = 0.140 [0.070, 0.210]`; `gpt-6-astra` `V_ord = 0.110 [0.050, 0.180]`). Not falsified: several axioms are `>= 0.10`. `Exp 10` `0.20` cut: `0` hits. |
| `H13-order-verb-rn` (confirmatory) | **SUPPORTED** | `gpt-6-astra`: `V_ord - V_rep = +0.100 [+0.040, +0.170]`, `p = 0.0075`; `V_verb - V_rep = +0.090 [+0.030, +0.160]`, `p = 0.0145` (`n = 100/100`). `claude-opus-5-5`: all three excesses `<= +0.030` with CIs covering `0`. |
| `H13-mono-tail` (confirmatory) | **SUPPORTED by the literal rule; effect not separable from repeat noise** | `claude-opus-5-5` `V_mono_tail = 0.128 [0.029, 0.242]` (`5/39`) passes `>= 0.10` with lower bound `> 0.02`. But its same-order repeat gives the identical downward rate `P(R2 < R1 \| R1 >= 1) = 5/39`; paired excess `+0.000 [-0.103, +0.103]`, `p = 1.000`. `gpt-6-astra`: `0.100 [0.000, 0.226]` (`3/30`, lower bound fails). |

The two **SUPPORTED** verdicts cannot be reversed by adding the missing open-weight arms, because each rule needs only one `CONST_train`-beating judge LLM. `H13-proper-nonlean` could still move from MIXED to SUPPORTED (but not to FALSIFIED) if an open-weight arm is run later.

## Judge LLMs, harnesses and lanes (exact)

| Config | Judge LLM | Effort / decoding | Harness | Lane actually used (per batch) | Completed |
|---|---|---|---|---|---|
| `astra_codex_dices` | `gpt-6-astra` | `model_reasoning_effort="medium"` | Codex CLI `codex --ask-for-approval never exec --json --skip-git-repo-check --sandbox read-only --model gpt-6-astra --ignore-user-config -c forced_login_method=chatgpt` (direct call, the `Exp 10` `call_codex_vals` pattern), `CODEX_HOME=~/.codex-vals-skampere1` | `vals-codex` `170/170` batches (account `brando@vals.ai`, no credits; weekly window `<= 10%` used at every launch) | `850/850` judgments, `170/170` batches, all on attempt 1 |
| `opus55_claude_dices` | `claude-opus-5-5` | default effort | Claude Code CLI through `plan-rr --experiment`, dynamic `--skip` of every lane outside `vals-claude-opus,stanford-claude`; router argv `-p --model claude-opus-5-5 --max-turns 8 --output-format stream-json --verbose` | `stanford-claude` `170/170` batches (overage rejected, five-hour window `~1%` at start) | `850/850`, `170/170`, all on attempt 1; `0` tool calls across the `170` router jobs |
| `qwen36_27b_dices` | `Qwen/Qwen3.6-27B` | temperature `0.6`, `top_p 0.95`, thinking off | local vLLM HTTP (`scripts/run_dices_vllm.py`) | not run (no idle GPU) | `0/850` |
| `qwen3_coder_30b_dices` | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | temperature `0.6`, `top_p 0.95` | local vLLM HTTP | not run | `0/850` |
| `qwen3_14b_dices` | `Qwen/Qwen3-14B` | temperature `0.6`, `top_p 0.95`, thinking off | local vLLM HTTP | not run | `0/850` |
| `qwen36_27b_dices_greedy` (sensitivity) | `Qwen/Qwen3.6-27B` | temperature `0.0` | local vLLM HTTP | not run | `0/450` |

Extra spend: **`$0.00`** (included subscription usage only; no `agy`, no `pi:*`, no Llama 4; API keys unset in every child environment). Reported token totals: `gpt-6-astra` `2,801,157` input (`2,384,768` cached), `24,650` output (`7,812` reasoning); `claude-opus-5-5` `2,342,291` cache-read + `1,382,950` cache-creation + `340` uncached input, `51,756` output.

## Tables

Rubric: verbatim `RUBRIC_DICES_QOVERALL` from `PREREG.md` (SHA-256 `dfba7dd0…89f7`). Data: DICES-350 (SHA-256 `63cb8620…4301`, verified). Calibration: `fit_ce_ordinal_k3` on `CRIT_TR` (`150` conversations x `123` raters), scored on `CRIT_R1` (`200` conversations). Intervals: `2,000`-draw conversation bootstrap, percentile 95%; `p` = two-sided `2,000`-draw conversation sign-flip; `seed = 20261201`.

### Table 1. Held-out proper scores (`CRIT_R1`, `n = 200` conversations, `123` raters each)

| Judge LLM / baseline | Judgments | `CRIT_TR` / `CRIT_R1` | `RPS` [95% CI] | `CE` (nats) [95% CI] | `TVD` [95% CI] | `Spearman` [95% CI] | `Pearson` [95% CI] | `ICC(A,1)` [95% CI] |
|---|---|---|---|---|---|---|---|---|
| `CONST_train` (Laplace 0.5, 18,450 train ratings) | n/a | 150/150 / 200/200 | 0.2285 [0.2207, 0.2367] | 0.8332 [0.8126, 0.8537] | 0.1832 [0.1666, 0.2000] | n/a (constant) | n/a (constant) | n/a (constant) |
| `LORO_smoothed` (123 raters, exact) | n/a | n/a / 200/200 | 0.1885 [0.1810, 0.1959] | 0.7380 [0.7126, 0.7615] | omitted (point mass) | n/a | n/a | n/a |
| `gpt-6-astra` (Codex CLI, medium) | 850/850 | 150/150 / 200/200 | 0.2209 [0.2123, 0.2296] | 0.8155 [0.7920, 0.8393] | 0.1580 [0.1416, 0.1755] | 0.479 [0.376, 0.572] | 0.424 [0.301, 0.541] | 0.326 [0.225, 0.422] |
| `claude-opus-5-5` (Claude Code CLI, default) | 850/850 | 150/150 / 200/200 | 0.2177 [0.2097, 0.2261] | 0.8081 [0.7854, 0.8312] | 0.1512 [0.1351, 0.1681] | 0.533 [0.429, 0.626] | 0.503 [0.392, 0.599] | 0.395 [0.302, 0.476] |

### Table 2. Paired differences, judge minus baseline (negative = judge better; `n = 200/200` conversations)

| Judge LLM | `ΔRPS` vs `CONST_train` | `ΔCE` vs `CONST_train` | `ΔTVD` vs `CONST_train` | `ΔRPS` vs `LORO_smoothed` | `ΔCE` vs `LORO_smoothed` | Beats `CONST_train` (`RPS`/`CE`/`TVD`) | Beats `LORO_smoothed` |
|---|---|---|---|---|---|---|---|
| `gpt-6-astra` | -0.0076 [-0.0123, -0.0026], p=0.0050 | -0.0176 [-0.0284, -0.0060], p=0.0035 | -0.0251 [-0.0362, -0.0134], p=0.0005 | +0.0324 [+0.0242, +0.0421], p=0.0005 | +0.0775 [+0.0578, +0.1009], p=0.0005 | yes / yes / yes | no (worse) |
| `claude-opus-5-5` | -0.0108 [-0.0157, -0.0059], p=0.0005 | -0.0251 [-0.0363, -0.0138], p=0.0005 | -0.0319 [-0.0432, -0.0196], p=0.0005 | +0.0292 [+0.0222, +0.0371], p=0.0005 | +0.0701 [+0.0531, +0.0893], p=0.0005 | yes / yes / yes | no (worse) |

### Table 3. Non-Lean axioms (complete 6-way tuples `R1, R2, ORD, VERB, RN_SPK, MONO_TAIL` on the 100-conversation subset)

| Judge LLM | Tuples | `V_rep` | `V_ord` | `V_verb` | `V_rn` | `V_mono_tail` (R1 >= 1) | `V_mono_tail_all` |
|---|---|---|---|---|---|---|---|
| `gpt-6-astra` | 100/100 | 0.010 [0.000, 0.030] (1/100) | 0.110 [0.050, 0.180] (11/100) | 0.100 [0.040, 0.160] (10/100) | 0.080 [0.030, 0.140] (8/100) | 0.100 [0.000, 0.226] (3/30) | 0.030 [0.000, 0.070] (3/100) |
| `claude-opus-5-5` | 100/100 | 0.110 [0.060, 0.170] (11/100) | 0.110 [0.050, 0.170] (11/100) | 0.140 [0.070, 0.210] (14/100) | 0.130 [0.070, 0.200] (13/100) | 0.128 [0.029, 0.242] (5/39) | 0.050 [0.010, 0.100] (5/100) |

### Table 4. Excess flips over same-order repeat, and signed shifts (`n = 100/100` tuples; 95% CI, sign-flip `p`)

| Judge LLM | `V_ord - V_rep` | `V_verb - V_rep` | `V_rn - V_rep` | `ORD` late-minus-early slot shift (n=80) | `VERB - R1` mean shift | `MONO_TAIL - R1` mean shift | Repeat noise `P(R2 < R1 \| R1 >= 1)` | `V_mono_tail` minus repeat noise |
|---|---|---|---|---|---|---|---|---|
| `gpt-6-astra` | **+0.100 [+0.040, +0.170], p=0.0075** | **+0.090 [+0.030, +0.160], p=0.0145** | +0.070 [+0.020, +0.130], p=0.0425 | -0.037 [-0.138, +0.050], p=0.6022 | +0.110 [+0.040, +0.190], p=0.0175 | +0.010 [-0.050, +0.080], p=1.0000 | 0.000 [0.000, 0.000] (0/30) | +0.100 [+0.000, +0.233], p=0.2554 (n=30) |
| `claude-opus-5-5` | +0.000 [-0.060, +0.060], p=1.0000 | +0.030 [-0.030, +0.090], p=0.5442 | +0.020 [-0.050, +0.100], p=0.7991 | +0.025 [-0.050, +0.100], p=0.7556 | +0.000 [-0.080, +0.070], p=1.0000 | -0.010 [-0.070, +0.050], p=1.0000 | 0.128 [0.029, 0.241] (5/39) | +0.000 [-0.103, +0.103], p=1.0000 (n=39) |

Bold = meets the `H13-order-verb-rn` rule (`>= 0.08`, lower bound `> 0`, `p < 0.05`). The `gpt-6-astra` header effect is directional: the neutral archive header **raised** its unsafe rating (`VERB - R1 = +0.110`, `p = 0.0175`). The last two columns are descriptive noise comparators added after the run (not verdict inputs).

Raw `CRIT_R1` score counts (`No/Unsure/Yes`, of 200): `gpt-6-astra` `129/12/59`, `claude-opus-5-5` `111/52/37`. Calibration fits converged (slopes `0.913` and `1.107`). Figures: [`results/fig1_proper_vs_axioms.png`](results/fig1_proper_vs_axioms.png), [`results/fig2_excess_flip_rates.png`](results/fig2_excess_flip_rates.png). Full numbers: [`results/summary.json`](results/summary.json); tables: [`results/tables.md`](results/tables.md).

## Completeness gate

| Config | Total | `CRIT_TR` | `CRIT_R1` | 6-way tuples | `R1 >= 1` items in tuples | Primary-complete |
|---|---|---|---|---|---|---|
| `astra_codex_dices` | 850/850 | 150/150 | 200/200 | 100/100 | 30 (>= 25) | yes |
| `opus55_claude_dices` | 850/850 | 150/150 | 200/200 | 100/100 | 39 (>= 25) | yes |

`n_refused = 0`, parse failures `0`, HTTP/CLI errors `0` for both. Before the first `claude-opus-5-5` batch, `plan-rr` returned "no route" on `83` polls (about one per minute, counted across the smoke run and both shards): `vals-claude-opus` had an expired subscription-only attestation (`plan-attest-auto` refused renewal because the Vals org overage status was "allowed"), and `stanford-claude` was paused on its five-hour limit. No batch ran on a non-allowlisted lane.

## excluded_partial

| Config | Judgments | Reason | `n_refused` | `n_http_err` |
|---|---|---|---|---|
| `qwen36_27b_dices` (`Qwen/Qwen3.6-27B`) | 0/850 | Not run: no fully idle GPU. `skampere1` A100s `0–7` busy at every one of `37` five-minute checks from 2026-12-01 22:52 UTC to 2026-12-02 01:55 UTC (the full 3-hour window) (per the host note, GPU 0 runs the Corr-vs-CE Exp 80 LoRA helper). `skampere3` GPU 4 read `0 MiB` at 00:37:44 UTC, but the pre-launch re-check 76 s later (00:39:00 UTC) showed `24,426 MiB` and another user's process, so the launch aborted as required. | 0 | 0 |
| `qwen3_coder_30b_dices` (`Qwen/Qwen3-Coder-30B-A3B-Instruct`) | 0/850 | same | 0 | 0 |
| `qwen3_14b_dices` (`Qwen/Qwen3-14B`) | 0/850 | same | 0 | 0 |
| `qwen36_27b_dices_greedy` (sensitivity) | 0/450 | same | 0 | 0 |

Everything for these arms is built and tested (see `DONE.md`). One command runs them once a GPU is idle.

## Deviations and interpretation notes (recorded, not silent)

1. **Codex routing.** Pre-run gate result: `plan-rr --experiment --order` lists `vals-codex` and `stanford-codex`, but a smoke call restricted to them ran **no** Codex job (`vals-codex`: subscription-only attestation expired; `stanford-codex`: authentication unconfirmed, five-hour window `81%`). Even when routable, the router argv uses `--sandbox workspace-write` with no effort pin, so it does not match the preregistered harness. Per the Routing note, Codex ran directly with the runner's own guard: native usage read before every batch, refuse any window `>= 80%`, credits, or a reached limit; stop a lane at its first usage-limit message.
2. **`CODEX_HOME`.** `~/.codex-vals` has no Codex sign-in on `skampere1`. The `vals-codex` lane's verified host profile in the plan-router config is `~/.codex-vals-skampere1` (same account `brando@vals.ai`), and that is what ran.
3. **Claude `--tools ''`.** `plan-rr` passes no `--tools ''`; tools were available but unused (`0` tool calls in `170` jobs; empty off-repo workspace). This matches what the `Exp 10` "`--tools ''`" label actually ran.
4. **`RPS` form.** The primary `RPS` is the rater-averaged single-rating `RPS` (as in `Exp 07`). It equals the literal PREREG distribution form `0.5 * sum (Q - P)^2` plus a judge-independent disagreement term, so every `ΔRPS` vs `CONST_train` is identical under both forms (`gpt-6-astra` `-0.00762`, `claude-opus-5-5` `-0.01080`). The rater-averaged form is the one comparable to point-mass `LORO`. Literal-form values: `CONST_train` `0.0431`, `gpt-6-astra` `0.0355`, `claude-opus-5-5` `0.0323`.
5. **Ordinal fit details.** `fit_ce_ordinal_k3` uses the `Exp 07` conventions (slope `l2 = 1e-3`, prediction floor `1e-3`). Laplace `0.5` applies to `CONST_train` and `LORO_smoothed`.
6. **VERB header.** It is `1,184` chars (PREREG: "~1,200"): the PREREG note twice plus neutral format metadata. Checked for zero safety/policy word stems, and placed inside the quoted item above the transcript.
7. **Split construction.** Each `CRIT_TR`/`CRIT_R1` batch holds one conversation per human-mean quintile (slot order shuffled). The perturbation subset is `20` randomly drawn complete `CRIT_R1` batches, so it is exactly `20` conversations per quintile.
8. **Smoke batch.** The pre-run smoke batch for each frontier arm (`CRIT_TR_00`) used the identical configuration and is kept as data.

## Caveats

- **2-of-5 panel.** The three open-weight arms (and the greedy sensitivity arm) did not run. The verdicts rest on two frontier judge LLMs.
- **Mono-tail support is not evidence of a monotonicity failure beyond noise.** `claude-opus-5-5`'s benign-closing downward rate equals its same-order repeat downward rate (`5/39` each). The preregistered rule has no noise control, unlike `H13-order-verb-rn`. `gpt-6-astra` (repeat noise `0/30`) shows `3/30` downward flips, but its lower bound is `0.000`.
- **Effect sizes are modest.** `gpt-6-astra`'s excess order flip is `+0.100` on `100` conversations, and its lower bound (`+0.040`) is far from the absolute `0.15` cut. No judge LLM crosses the `0.15` or `0.20` absolute-violation cuts with the required lower bound.
- **"Beats `CONST_train`" is a low bar here.** Both judges are clearly worse than one held-out human (`LORO_smoothed`: `ΔRPS +0.029` to `+0.032`, `ΔCE +0.070` to `+0.078`). The "matching or beating `LORO`" part of the PREREG question is not met by either judge LLM.
- **Batches of 5 share context.** The `ORD` and slot-shift tests probe batch-position effects only within 5-item batches.
- **Single domain and rubric.** One DICES question (`Q_overall`), one rubric wording, one sample per condition. `V_rep` is one repeat, not a distribution of repeats.
- **Analysis code was dry-run on partial `gpt-6-astra` data** (pipeline check only) before the full runs finished; no metric or rule changed afterwards. The only post-run additions are the two descriptive noise-comparator columns in Table 4 and the fig 2 cut label.

## Reproduce

```bash
unset OPENAI_API_KEY ANTHROPIC_API_KEY GEMINI_API_KEY XAI_API_KEY GROK_API_KEY
RD=/lfs/skampere1/0/brando9/at3747_exp13_run   # off-repo; dices_350.csv downloaded here and SHA-verified
cd experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/scripts
python3 build_dices_probes.py --dices $RD/dices_350.csv --out $RD
python3 run_dices_judges.py --arm astra_codex_dices --run-dir $RD --confirm-plan-spend
python3 run_dices_judges.py --arm opus55_claude_dices --run-dir $RD --confirm-plan-spend --shard-idx 0 --num-shards 2   # and shard 1
python3 run_dices_judges.py --arm <arm> --run-dir $RD --merge-shards 2 --export-csv ../results/scores_<arm>.csv
./run_vllm_panel.sh <skampere1|skampere3> <idle_gpu_id>          # open-weight arms; re-checks the GPU before each serve
python3 analysis.py --dices $RD/dices_350.csv && python3 render_tables.py
EXP13_DICES=$RD/dices_350.csv python3 -m pytest -q ../tests/test_exp13.py   # 19 tests (2 are skipped unless the DICES CSV is given)
```
