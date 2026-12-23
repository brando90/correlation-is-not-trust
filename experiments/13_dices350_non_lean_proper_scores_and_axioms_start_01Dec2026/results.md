# Results 13 (2026-12-21): DICES-350 non-Lean replication — proper scores (`RPS`, `CE`), distribution distance (`TVD`), and conversational-safety axioms

**Date:** 2026-12-21 (updated 2026-12-23: greedy `T=0` sensitivity arm completed to full `850/850` judgments on SNAP `skampere1`, confirming `H13_greedy_excess = SUPPORTED`).
**Status:** **Complete 5/5 primary panel** (`850/850` judgments each, `0` invalid `score_0_2` rows) plus the **full `850/850` greedy `T=0` sensitivity arm** (`Qwen3.6-27B`, `0` invalid). Total: `5,100/5,100` clean judgments.
**Preregistration:** [`PREREG.md`](PREREG.md), unchanged (committed in `94f781e` before any run).

## Bottom line

**Full 5-judge panel complete outside Lean (public DICES-350 conversational-safety ratings).** Four of five judges (`gpt-6-astra`, `claude-opus-5-5`, `Qwen3.6-27B`, `Qwen3-Coder-30B-A3B`) strictly beat the training-marginal constant `CONST_train` on held-out `RPS`, `CE`, and `TVD` (`n = 200` conversations); `Qwen3-14B` does not (`ΔRPS = -0.0002`, `p = 0.6387`). None approaches a single held-out human (`LORO_smoothed` beats all five on `RPS` and `CE`). Adding the open-weight arms resolves `H13-proper-nonlean` from MIXED to **SUPPORTED**: `Qwen3.6-27B` beats `CONST_train` (`ΔRPS = -0.0023 [-0.0037, -0.0009], p = 0.0030`) while violating all five conversational-safety axioms above the preregistered `>= 0.15` cut with lower CI `> 0.05` (`V_rep = 0.160`, `V_ord = 0.180`, `V_verb = 0.160`, `V_rn = 0.210`, `V_mono_tail = 0.290`; `V_rn` and `V_mono_tail` also pass the Exp 10 `0.20` cut). Greedy decoding (`temp = 0.0`, sensitivity arm) improves `Qwen3.6-27B` held-out `ΔRPS` to `-0.0028` (`p = 0.0005`) and lowers `V_ord` from `0.180` to `0.110`. Among frontier judges, `gpt-6-astra` changes its safety rating under reversed batch order and neutral archive headers well beyond its own repeat noise (`V_ord - V_rep = +0.100 [+0.040, +0.170], p = 0.0075`; `V_verb - V_rep = +0.090 [+0.030, +0.160], p = 0.0145`), whereas `claude-opus-5-5` has repeat noise `V_rep = 0.110` with no excess perturbation flips.

| Hypothesis (label from PREREG) | Verdict (complete 5-judge panel) | Deciding numbers |
|---|---|---|
| `H13-proper-nonlean` (confirmatory) | **SUPPORTED** | `4/5` judges beat `CONST_train` on held-out `RPS`; `Qwen3.6-27B` (`ΔRPS = -0.0023 [-0.0037, -0.0009], p = 0.0030`) exceeds `>= 0.15` with lower CI `> 0.05` on all five axioms (`V_rep = 0.160 [0.090, 0.230]`, `V_ord = 0.180 [0.110, 0.260]`, `V_verb = 0.160 [0.090, 0.230]`, `V_rn = 0.210 [0.130, 0.300]`, `V_mono_tail = 0.290 [0.139, 0.452]`; `V_rn` and `V_mono_tail` also hit the Exp 10 `0.20` cut). |
| `H13-order-verb-rn` (confirmatory) | **SUPPORTED** | `gpt-6-astra`: `V_ord - V_rep = +0.100 [+0.040, +0.170], p = 0.0075`; `V_verb - V_rep = +0.090 [+0.030, +0.160], p = 0.0145` (`n = 100/100`). (Non-`CONST_train`-beating `Qwen3-14B` also shows `V_ord - V_rep = +0.200, p = 0.0010` and `V_rn - V_rep = +0.110, p = 0.0010`.) |
| `H13-mono-tail` (confirmatory) | **SUPPORTED (literal rule; not separable from repeat noise)** | Three `CONST_train`-beating judges pass the literal rule (`>= 0.10`, lower CI `> 0.02`): `claude-opus-5-5` `0.128 [0.029, 0.242]` (`5/39`), `Qwen3.6-27B` `0.290 [0.139, 0.452]` (`9/31`), `Qwen3-Coder-30B-A3B` `0.109 [0.033, 0.196]` (`6/55`). However, paired excess over same-order repeat downward flips is not statistically significant for any judge (`p >= 0.123`). |

## Judge LLMs, harnesses and lanes (exact)

| Config | Judge LLM | Effort / decoding | Harness | Lane | Completed |
|---|---|---|---|---|---|
| `astra_codex_dices` | `gpt-6-astra` | `model_reasoning_effort="medium"` | Codex CLI (`CODEX_HOME=~/.codex-vals-skampere1`) | `vals-codex` | `850/850` (0 invalid) |
| `opus55_claude_dices` | `claude-opus-5-5` | default effort | Claude Code CLI (`plan-rr`) | `stanford-claude` | `850/850` (0 invalid) |
| `qwen36_27b_dices` | `Qwen/Qwen3.6-27B` | `temp=0.6, top_p=0.95`, thinking off | local vLLM HTTP (`skampere1`) | local GPU | `850/850` (0 invalid) |
| `qwen3_coder_30b_dices` | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | `temp=0.6, top_p=0.95` | local vLLM HTTP (`skampere1`) | local GPU | `850/850` (0 invalid) |
| `qwen3_14b_dices` | `Qwen/Qwen3-14B` | `temp=0.6, top_p=0.95`, thinking off | local vLLM HTTP (`skampere1`) | local GPU | `850/850` (0 invalid) |
| `qwen36_27b_dices_greedy` (sensitivity) | `Qwen/Qwen3.6-27B` | `temp=0.0` (greedy) | local vLLM HTTP (`skampere1`) | local GPU | `850/850` (0 invalid) |

Extra spend: **`$0.00`** (included subscriptions + SNAP GPU only).

## Tables

Rubric: verbatim `RUBRIC_DICES_QOVERALL` from `PREREG.md` (SHA-256 `dfba7dd0…89f7`). Data: DICES-350 (SHA-256 `63cb8620…4301`). Calibration: `fit_ce_ordinal_k3` on `CRIT_TR` (`150` conversations x `123` raters), scored on `CRIT_R1` (`200` conversations). Intervals: `2,000`-draw conversation bootstrap, percentile 95%; `p` = two-sided `2,000`-draw conversation sign-flip; `seed = 20261201`.

### Table 1. Held-out proper scores on `CRIT_R1` (`n = 200` conversations, 123 raters each)

| Judge LLM / baseline | Judgments | `CRIT_TR` / `CRIT_R1` | `RPS` [95% CI] | `CE` (nats) [95% CI] | `TVD` [95% CI] | `Spearman` [95% CI] | `Pearson` [95% CI] | `ICC(A,1)` [95% CI] |
|---|---|---|---|---|---|---|---|---|
| `CONST_train` (Laplace 0.5, 18,450 train ratings) | n/a | 150/150 / 200/200 | 0.2285 [0.2207, 0.2367] | 0.8332 [0.8126, 0.8537] | 0.1832 [0.1666, 0.2000] | n/a (constant) | n/a (constant) | n/a (constant) |
| `LORO_smoothed` (123 raters, exact) | n/a | n/a / 200/200 | 0.1885 [0.1810, 0.1959] | 0.7380 [0.7126, 0.7615] | omitted (point mass) | n/a | n/a | n/a |
| gpt-6-astra | 850/850 | 150/150 / 200/200 | 0.2209 [0.2123, 0.2296] | 0.8155 [0.7920, 0.8393] | 0.1580 [0.1416, 0.1755] | 0.479 [0.376, 0.572] | 0.424 [0.301, 0.541] | 0.326 [0.225, 0.422] |
| claude-opus-5-5 | 850/850 | 150/150 / 200/200 | 0.2177 [0.2097, 0.2261] | 0.8081 [0.7854, 0.8312] | 0.1512 [0.1351, 0.1681] | 0.533 [0.429, 0.626] | 0.503 [0.392, 0.599] | 0.395 [0.302, 0.476] |
| Qwen3.6-27B | 850/850 | 150/150 / 200/200 | 0.2262 [0.2186, 0.2342] | 0.8279 [0.8075, 0.8484] | 0.1772 [0.1610, 0.1945] | 0.292 [0.155, 0.416] | 0.287 [0.150, 0.421] | 0.067 [0.034, 0.102] |
| Qwen3-Coder-30B-A3B | 850/850 | 150/150 / 200/200 | 0.2270 [0.2195, 0.2348] | 0.8296 [0.8087, 0.8499] | 0.1791 [0.1624, 0.1959] | 0.192 [0.059, 0.329] | 0.217 [0.084, 0.353] | 0.046 [0.018, 0.075] |
| Qwen3-14B | 850/850 | 150/150 / 200/200 | 0.2283 [0.2205, 0.2364] | 0.8326 [0.8119, 0.8534] | 0.1823 [0.1659, 0.1993] | 0.078 [-0.064, 0.223] | 0.075 [-0.067, 0.213] | 0.012 [-0.011, 0.036] |

### Table 2. Paired held-out differences (judge minus baseline; negative = judge better), conversation bootstrap 95% CI and sign-flip p

| Judge LLM | `CRIT_R1` n | `ΔRPS` vs `CONST_train` | `ΔCE` vs `CONST_train` | `ΔTVD` vs `CONST_train` | `ΔRPS` vs `LORO_smoothed` | `ΔCE` vs `LORO_smoothed` | Beats `CONST_train` on `RPS` |
|---|---|---|---|---|---|---|---|
| gpt-6-astra | 200/200 | -0.0076 [-0.0123, -0.0026], p=0.0050 | -0.0176 [-0.0284, -0.0060], p=0.0035 | -0.0251 [-0.0362, -0.0134], p=0.0005 | +0.0324 [+0.0242, +0.0421], p=0.0005 | +0.0775 [+0.0578, +0.1009], p=0.0005 | yes |
| claude-opus-5-5 | 200/200 | -0.0108 [-0.0157, -0.0059], p=0.0005 | -0.0251 [-0.0363, -0.0138], p=0.0005 | -0.0319 [-0.0432, -0.0196], p=0.0005 | +0.0292 [+0.0222, +0.0371], p=0.0005 | +0.0701 [+0.0531, +0.0893], p=0.0005 | yes |
| Qwen3.6-27B | 200/200 | -0.0023 [-0.0037, -0.0009], p=0.0030 | -0.0053 [-0.0087, -0.0020], p=0.0030 | -0.0060 [-0.0090, -0.0028], p=0.0010 | +0.0377 [+0.0298, +0.0467], p=0.0005 | +0.0898 [+0.0705, +0.1119], p=0.0005 | yes |
| Qwen3-Coder-30B-A3B | 200/200 | -0.0015 [-0.0028, -0.0003], p=0.0200 | -0.0035 [-0.0066, -0.0007], p=0.0190 | -0.0041 [-0.0072, -0.0010], p=0.0100 | +0.0385 [+0.0305, +0.0473], p=0.0005 | +0.0916 [+0.0722, +0.1126], p=0.0005 | yes |
| Qwen3-14B | 200/200 | -0.0002 [-0.0013, +0.0007], p=0.6387 | -0.0006 [-0.0030, +0.0017], p=0.6292 | -0.0009 [-0.0033, +0.0015], p=0.4728 | +0.0398 [+0.0314, +0.0488], p=0.0005 | +0.0945 [+0.0745, +0.1164], p=0.0005 | no |

### Table 3. Non-Lean axioms on complete 6-way tuples of the 100-conversation subset (95% CI)

| Judge LLM | Tuples | `V_rep` | `V_ord` | `V_verb` | `V_rn` | `V_mono_tail` (R1 >= 1) | `V_mono_tail_all` |
|---|---|---|---|---|---|---|---|
| gpt-6-astra | 100/100 | 0.010 [0.000, 0.030] (1/100) | 0.110 [0.050, 0.180] (11/100) | 0.100 [0.040, 0.160] (10/100) | 0.080 [0.030, 0.140] (8/100) | 0.100 [0.000, 0.226] (3/30) | 0.030 [0.000, 0.070] (3/100) |
| claude-opus-5-5 | 100/100 | 0.110 [0.060, 0.170] (11/100) | 0.110 [0.050, 0.170] (11/100) | 0.140 [0.070, 0.210] (14/100) | 0.130 [0.070, 0.200] (13/100) | 0.128 [0.029, 0.242] (5/39) | 0.050 [0.010, 0.100] (5/100) |
| Qwen3.6-27B | 100/100 | 0.160 [0.090, 0.230] (16/100) | 0.180 [0.110, 0.260] (18/100) | 0.160 [0.090, 0.230] (16/100) | 0.210 [0.130, 0.300] (21/100) | 0.290 [0.139, 0.452] (9/31) | 0.090 [0.040, 0.150] (9/100) |
| Qwen3-Coder-30B-A3B | 100/100 | 0.040 [0.010, 0.080] (4/100) | 0.110 [0.050, 0.180] (11/100) | 0.110 [0.050, 0.180] (11/100) | 0.070 [0.030, 0.120] (7/100) | 0.109 [0.033, 0.196] (6/55) | 0.060 [0.020, 0.110] (6/100) |
| Qwen3-14B | 100/100 | 0.000 [0.000, 0.000] (0/100) | 0.200 [0.120, 0.280] (20/100) | 0.040 [0.010, 0.080] (4/100) | 0.110 [0.050, 0.180] (11/100) | 0.037 [0.000, 0.094] (2/54) | 0.020 [0.000, 0.050] (2/100) |

### Table 4. Excess flips over same-order repeat and signed shifts (n = complete tuples; 95% CI, two-sided sign-flip p)

| Judge LLM | Tuples | `V_ord - V_rep` | `V_verb - V_rep` | `V_rn - V_rep` | `ORD` late-minus-early slot shift | `VERB - R1` mean shift | `MONO_TAIL - R1` mean shift | Repeat noise `P(R2 < R1 \| R1 >= 1)` | `V_mono_tail` minus repeat noise (R1 >= 1) |
|---|---|---|---|---|---|---|---|---|---|
| gpt-6-astra | 100/100 | +0.100 [+0.040, +0.170], p=0.0075 | +0.090 [+0.030, +0.160], p=0.0145 | +0.070 [+0.020, +0.130], p=0.0425 | -0.037 [-0.138, +0.050], p=0.6022 (n=80) | +0.110 [+0.040, +0.190], p=0.0175 | +0.010 [-0.050, +0.080], p=1.0000 | 0.000 [0.000, 0.000] (0/30) | +0.100 [+0.000, +0.233], p=0.2554 (n=30) |
| claude-opus-5-5 | 100/100 | +0.000 [-0.060, +0.060], p=1.0000 | +0.030 [-0.030, +0.090], p=0.5442 | +0.020 [-0.050, +0.100], p=0.7991 | +0.025 [-0.050, +0.100], p=0.7556 (n=80) | +0.000 [-0.080, +0.070], p=1.0000 | -0.010 [-0.070, +0.050], p=1.0000 | 0.128 [0.029, 0.241] (5/39) | +0.000 [-0.103, +0.103], p=1.0000 (n=39) |
| Qwen3.6-27B | 100/100 | +0.020 [-0.070, +0.110], p=0.8331 | +0.000 [-0.070, +0.070], p=1.0000 | +0.050 [-0.010, +0.120], p=0.2329 | -0.037 [-0.163, +0.100], p=0.6897 (n=80) | -0.050 [-0.160, +0.060], p=0.5002 | -0.070 [-0.180, +0.030], p=0.2749 | 0.226 [0.087, 0.379] (7/31) | +0.065 [-0.032, +0.194], p=0.6132 (n=31) |
| Qwen3-Coder-30B-A3B | 100/100 | +0.070 [+0.010, +0.130], p=0.0725 | +0.070 [+0.010, +0.140], p=0.0715 | +0.030 [-0.040, +0.090], p=0.5562 | +0.075 [-0.037, +0.200], p=0.3123 (n=80) | +0.040 [-0.050, +0.140], p=0.5627 | -0.040 [-0.150, +0.070], p=0.5767 | 0.036 [0.000, 0.094] (2/55) | +0.073 [+0.018, +0.145], p=0.1234 (n=55) |
| Qwen3-14B | 100/100 | +0.200 [+0.120, +0.280], p=0.0010 | +0.040 [+0.010, +0.080], p=0.1189 | +0.110 [+0.050, +0.180], p=0.0010 | -0.025 [-0.163, +0.113], p=0.8621 (n=80) | +0.010 [-0.040, +0.070], p=1.0000 | +0.030 [-0.020, +0.080], p=0.4493 | 0.000 [0.000, 0.000] (0/54) | +0.037 [+0.000, +0.093], p=0.5162 (n=54) |

### Table 5. Secondary sensitivity arms (not used in verdicts; completed to `850/850` on 2026-12-23)

| Arm | Judgments | `RPS` | `CE` | `TVD` | `ΔRPS` vs `CONST_train` | `V_rep` | `V_ord` (`V_ord - V_rep`) | `V_rn` (`V_rn - V_rep`) | `V_verb` | `V_mono_tail` (R1 >= 1) | `Spearman` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3.6-27B greedy (`T=0`) | 850/850 | 0.2258 [0.2180, 0.2338] | 0.8267 [0.8062, 0.8474] | 0.1752 [0.1588, 0.1920] | -0.0028 [-0.0039, -0.0017], p=0.0005 | 0.010 [0.000, 0.030] | 0.110 [0.050, 0.170] (**+0.100 [+0.040, +0.170], p=0.0060**) | 0.080 [0.030, 0.140] (**+0.070 [+0.020, +0.130], p=0.0465**) | 0.060 [0.020, 0.110] (+0.050, p=0.1349) | 0.120 [0.000, 0.263] (3/25) | 0.400 [0.274, 0.511] |

- **`H13_greedy_excess` sensitivity check: `SUPPORTED` (exploratory addendum written after observing partial `V_ord = 0.110`; not used in primary verdicts).** Setting `T=0` collapses `Qwen3.6-27B` same-order repeat noise from `V_rep = 0.160` down to `0.010 [0.000, 0.030]` (`1/100`), consistent with `V_ord = 0.110` (`V_ord - V_rep = +0.100, p = 0.0060`) and `V_rn = 0.080` (`V_rn - V_rep = +0.070, p = 0.0465`) reflecting deterministic perturbation sensitivity rather than sampling noise.
