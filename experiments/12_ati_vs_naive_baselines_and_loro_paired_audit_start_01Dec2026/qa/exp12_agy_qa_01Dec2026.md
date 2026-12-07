# QA Report: Experiment 12 (`12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026`, `2026-12-01`)

**Verdict: FIX**

**QA environment (read-only, zero edits, zero commits, zero API calls):** Reviewed at `origin/main` (`730f007`) on `skampere1` Linux by **Gemini 4 Carbon (Medium)** inside the Antigravity CLI harness.

---

## Summary of Checks (1–6)

1. **Numbers in [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md) vs. CSVs & JSONs (`RPS`, `CE`, `TVD` first; `Spearman`, `Pearson`, `ICC(A,1)` after):**
   - **`RPS`, `CE`, `TVD`:** Every printed point value, 95% CI, sign-flip `p`-value, ratio, win count, OLS fit (`L79`), paired `LORO` row, and leave-one-study/lab-out entry across the Bottom line (`L47`), Short collaborator message (`L49`), Verdicts table (`L55–L57`), and Tables `1`, `2`, `3`, `4a`, `4b`, `6a`, and `6b` matches [summary.json](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/summary.json), [meta_prediction_mae.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/meta_prediction_mae.csv), [meta_prediction_paired.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/meta_prediction_paired.csv), [meta_prediction_per_unit.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/meta_prediction_per_unit.csv), [prospective_judges.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/prospective_judges.csv), [loro_paired.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/loro_paired.csv), and [prospective_leave_one_study_or_lab_out.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/prospective_leave_one_study_or_lab_out.csv) to all printed decimal places (**0 arithmetic mismatches**).
   - **`Spearman`, `Pearson`, `ICC(A,1)`:** Every printed correlation and `ICC(A,1)` entry across Tables `1`, `3`, `4a`, `4b`, and prose (`L59`, `L244`) matches [summary.json](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/summary.json) and the CSVs (**0 arithmetic mismatches**).
   - **Omissions & provenance mismatches found:** Table 5 (`L165–L172`) omits all 8 `[95% CI]` intervals under the column header `` `ATI_equal` (6) [95% CI] `` even though [ati9_prospective.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/ati9_prospective.csv) has them (**Defect 1**); `L31, L36, L43, L240` misstate the provenance of `3.3e-16` and `3.6e-08` as "in no file shipped" when both are in SHA-pinned/shipped JSONs, while `L37–L39` report unlogged ad-hoc OpenBLAS/AVX-512 numbers (**Defect 2**).
2. **Preregistered decision rules ([PREREG.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/PREREG.md#L88-L110)) re-applied by hand:**
   - `H12-ati-vs-naive` → **`FALSIFIED` *(provisional)*** confirmed: `test` `ΔMAE = -0.0123 [-0.0181, -0.0053] < 0` and prospective `MAE = 0.0200 <= 0.025`, but on prospective `n = 4` (`>=`), `0.0200 >= 0.0197` (`CONST_mean_tv`, ratio `1.0195`, wins `2/4`) and `0.0200 >= 0.0147` (`CONST_median_q_tv`, ratio `1.3613`, wins `1/4`); strict `>` (`0.0168 >= 0.0147`) also triggers falsification.
   - `H12-ati-vs-corr` → **`MIXED` *(provisional)*** confirmed: `MAE(ATI_cal_rps) - MAE(RHO_ols_tv)` is `-0.0017 <= +0.010` on `test` (`n = 18`) and `+0.0127` (`∈ (+0.010, +0.020]`) on prospective `>=` (`n = 4`); `ICC_ols_tv` sensitivity (`+0.0033`, `+0.0179`) is also `mixed`.
   - `H12-ati9-coverage` → **descriptive (no verdict)** confirmed: `ATI_9_min` (`>=`) = `0.3684, 0.7556, 0.6000, 0.2368` vs. `ATI_min` (`6`) = `0.3684, 0.8000, 0.6216, 0.2368`; `4/4 > 0.0000` controls on point estimate and lower 95% bound.
   - `H12-loro-paired` → **`SUPPORTED` *(provisional)*** confirmed: `2/4` complete prospective judge LLMs (`gpt-6-astra` upper bound `-0.0025 < 0`, `claude-opus-5-5` upper bound `-0.0053 < 0`) strictly beat `LORO_smoothed` on `RPS` (`Qwen/Qwen3.6-27B` `+0.0155`, `Qwen/Qwen3-Coder-30B-A3B-Instruct` `+0.0811`; partial `grok-4.7` and `microsoft/phi-4` excluded). In Table 4b (`24` Exp 07 `Q_loro_rps` rows), `17/24` have `ΔRPS` upper bound `< 0` (`luna6h|H2` misses at `+2.48e-06`) and `22/24` have `ΔCE` upper bound `< 0` (exceptions `sonnet5m|R4` `+0.0033` and `luna6h|R4` `+0.0517`).
3. **Claims vs. evidence, models/harnesses, dates, and terminology:**
   - Scoping on `n = 4` prospective, non-overclaiming of the rank-ordering prescription (`L49, L59`), and `PROVISIONAL` labeling on every verdict (`L24, L47, L49, L51, L55–L57, L239`) match the tables. Dates (`2026-12-01`), authoring harness/model (`Claude Opus 5.5` via `Claude Code CLI`, personal lane, effort high, `skampere2` CPU), and source models/harnesses are named.
   - **Defects found:** Stale pre-commit "no git history" note left in committed `results.md:5` (**Defect 3**); repo terminology violations (`"the thesis"` alone, `"cells"`, `"arms"`, and bare `"judges"`/`"judge"` in `L42, L49, L113, L220, L244`; **Defect 4**).
4. **Figures:**
   - All four PNGs ([fig1_meta_prediction_mae.png](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/fig1_meta_prediction_mae.png), [fig2_prospective_pred_vs_actual.png](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/fig2_prospective_pred_vs_actual.png), [fig3_loro_paired_forest.png](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/fig3_loro_paired_forest.png), [fig4_ati9_vs_ati6.png](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/fig4_ati9_vs_ati6.png)) exist, are embedded in `results.md:232–235`, and enable grid lines (`ax.grid(True)`) on all `10/10` subplots.
   - **Defect found:** Visual inspection of [fig2_prospective_pred_vs_actual.png](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/fig2_prospective_pred_vs_actual.png) shows `claude-opus-5-5` colliding directly over the `CONST_median_q` diamond marker in `RPS` and `CE`, and `Qwen/Qwen3-Coder-30B-A3B-Instruct` overflowing past the right axis boundary in all 3 panels while crossing the `y = x` line (**Defect 5**).
5. **Unit tests:**
   - Ran `python3 -m pytest experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/tests -q`: **`30 passed, 1 skipped, 0 failed`** (`3.55s`).
   - **Defect found:** `test_harvest_manifest_matches_shell_recipe` skipped on `skampere1` (whereas `results.md:6` claims `` `31/31` pass ``) and `scripts/analysis.py` fails Gate 0 on `skampere1` because [analysis.py](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/scripts/analysis.py#L52) hardcodes `HOST_ROOT = Path("/lfs/skampere2/0/brando9")` instead of falling back to `/lfs/skampere1/0/brando9` where the pinned files exist (**Defect 6**).
6. **[README.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/README.md) & links vs. [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md):**
   - All 15 relative links in `results.md`, 1 in `README.md`, and the `Exp 12` entry in [experiments/README.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/README.md#L10) resolve (`0` broken links; `DONE.md` is not present).
   - **Defects found:** [README.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/README.md#L4-L13) still says `Status: preregistered (... awaiting Stage 1 QA & commit before execution)` and `Planned outputs (Stage 2)` with no link to `results.md` (**Defect 7**); Tables `3`, `4`, `5`, and `6a` (`L184`) omit clickable links to 5 shipped CSVs in `results/` (**Defect 8**).

*(Hash/compile-receipt note: No compile-receipt exists in Experiment 12 and no external SHA-256 manifest in the repository pins any Experiment 12 file; each defect below explicitly marks which Experiment 12 file hashes it changes.)*

---

## Numbered Defects

### Defect 1 — Missing `[95% CI]` values in Table 5 (`ATI_equal (6) [95% CI]`)
- **Location:** [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md#L165-L172), lines `165–172` (under column header `` `ATI_equal` (6) [95% CI] `` on line `163`).
- **Hash impact:** Changes file hash of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md` (no compile-receipt or external pin affected).
- **Why it is wrong:** Column 6 of Table 5 (`L163`) is titled `` `ATI_equal` (6) [95% CI] ``, `AGENTS.md` requires 95% intervals, and [ati9_prospective.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/ati9_prospective.csv#L2-L9) + [summary.json](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/summary.json) compute `ATI_equal_6_ci_lo` and `ATI_equal_6_ci_hi` for all 8 rows (plotted in `fig4_ati9_vs_ati6.png`), but `results.md` prints only the point values (`0.7935`, `0.9271`, `0.8982`, `0.5932`, `0.8988`, `0.9574`, `0.9304`, `0.7131`) vs. source `[0.7397, 0.8513]`, `[0.8932, 0.9556]`, `[0.8596, 0.9360]`, `[0.5406, 0.6424]`, `[0.8675, 0.9292]`, `[0.9286, 0.9802]`, `[0.8958, 0.9603]`, `[0.6661, 0.7580]`.
- **Exact current lines (`L165–L172`):**
  ```markdown
  | `gpt-6-astra` | `>=` | 0.3684 [0.1794, 0.5527] | 0.3684 [0.1794, 0.5527] | `V_weak` | 0.7935 | 0.8426 [0.8005, 0.8853] | 0.1556 | 0.0222 | 0.0000 |
  | `claude-opus-5-5` | `>=` | 0.8000 [0.6875, 0.8637] | **0.7556** [0.5926, 0.8361] | `V_ord` | 0.9271 | 0.9020 [0.8662, 0.9370] | 0.2444 | 0.2000 | 0.0000 |
  | `Qwen/Qwen3.6-27B` | `>=` | 0.6216 [0.4375, 0.7778] | **0.6000** [0.4048, 0.6924] | `V_ord` | 0.8982 | 0.8704 [0.8303, 0.9072] | 0.4000 | 0.1556 | 0.0000 |
  | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | `>=` | 0.2368 [0.1304, 0.3333] | 0.2368 [0.1304, 0.3333] | `V_ms` | 0.5932 | 0.6560 [0.6108, 0.7051] | 0.2222 | 0.2222 | 0.2105 |
  | `gpt-6-astra` | `>` | 0.4595 [0.2941, 0.6305] | 0.4595 [0.2941, 0.6305] | `V_overc` | 0.8988 | 0.9128 [0.8851, 0.9385] | 0.1556 | 0.0222 | 0.0000 |
  | `claude-opus-5-5` | `>` | 0.8000 [0.6875, 0.8974] | 0.7556 [0.5926, 0.8542] | `V_ord` | 0.9574 | 0.9222 [0.8881, 0.9534] | 0.2444 | 0.2000 | 0.0000 |
  | `Qwen/Qwen3.6-27B` | `>` | 0.6216 [0.4375, 0.7895] | 0.6000 [0.4048, 0.6924] | `V_ord` | 0.9304 | 0.8918 [0.8584, 0.9230] | 0.4000 | 0.1556 | 0.0000 |
  | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | `>` | 0.2368 [0.1333, 0.3539] | 0.2368 [0.1333, 0.3539] | `V_ms` | 0.7131 | 0.7360 [0.6965, 0.7806] | 0.2222 | 0.2222 | 0.2105 |
  ```
- **Exact replacement text:**
  ```markdown
  | `gpt-6-astra` | `>=` | 0.3684 [0.1794, 0.5527] | 0.3684 [0.1794, 0.5527] | `V_weak` | 0.7935 [0.7397, 0.8513] | 0.8426 [0.8005, 0.8853] | 0.1556 | 0.0222 | 0.0000 |
  | `claude-opus-5-5` | `>=` | 0.8000 [0.6875, 0.8637] | **0.7556** [0.5926, 0.8361] | `V_ord` | 0.9271 [0.8932, 0.9556] | 0.9020 [0.8662, 0.9370] | 0.2444 | 0.2000 | 0.0000 |
  | `Qwen/Qwen3.6-27B` | `>=` | 0.6216 [0.4375, 0.7778] | **0.6000** [0.4048, 0.6924] | `V_ord` | 0.8982 [0.8596, 0.9360] | 0.8704 [0.8303, 0.9072] | 0.4000 | 0.1556 | 0.0000 |
  | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | `>=` | 0.2368 [0.1304, 0.3333] | 0.2368 [0.1304, 0.3333] | `V_ms` | 0.5932 [0.5406, 0.6424] | 0.6560 [0.6108, 0.7051] | 0.2222 | 0.2222 | 0.2105 |
  | `gpt-6-astra` | `>` | 0.4595 [0.2941, 0.6305] | 0.4595 [0.2941, 0.6305] | `V_overc` | 0.8988 [0.8675, 0.9292] | 0.9128 [0.8851, 0.9385] | 0.1556 | 0.0222 | 0.0000 |
  | `claude-opus-5-5` | `>` | 0.8000 [0.6875, 0.8974] | 0.7556 [0.5926, 0.8542] | `V_ord` | 0.9574 [0.9286, 0.9802] | 0.9222 [0.8881, 0.9534] | 0.2444 | 0.2000 | 0.0000 |
  | `Qwen/Qwen3.6-27B` | `>` | 0.6216 [0.4375, 0.7895] | 0.6000 [0.4048, 0.6924] | `V_ord` | 0.9304 [0.8958, 0.9603] | 0.8918 [0.8584, 0.9230] | 0.4000 | 0.1556 | 0.0000 |
  | `Qwen/Qwen3-Coder-30B-A3B-Instruct` | `>` | 0.2368 [0.1333, 0.3539] | 0.2368 [0.1333, 0.3539] | `V_ms` | 0.7131 [0.6661, 0.7580] | 0.7360 [0.6965, 0.7806] | 0.2222 | 0.2222 | 0.2105 |
  ```

---

### Defect 2 — Incorrect provenance claims on `3.3e-16`, `3.6e-08`, and Exp 11's host platform
- **Location:** [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md#L31-L43), lines `31`, `36`, `40`, `43`, and `240`.
- **Hash impact:** Changes file hash of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md`.
- **Why it is wrong:**
  1. `L36` and `L240` assert that the Exp 07 internal gate value `3.3e-16` is `"from an ad-hoc run, log not kept"` and `"in no file shipped with this experiment"`. In fact, `3.3306690738754696e-16` (`3.3e-16`) is committed in SHA-pinned [experiments/07_.../results/summary.json](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/results/summary.json) (`alignment.gate_a1_e68_max_abs_diff`, `436` checks).
  2. `L31`, `L36`, and `L43` assert that `3.6e-08` is `"in no file shipped with this experiment"`. In fact, [results/summary.json](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/summary.json) ships `"loro_paired": {"checks": {"judge_mean_vs_committed_max_abs_diff": 3.59696976370838e-08}}` (`3.60e-08`, at `luna6h|R4` across the `29` estimable `LORO` units); only the full `60`-unit `RPS` max is absent because `alignment_gate.json` stores `top_10` of all `240` `RPS`/`CE`/`TVD`/`ATI_cal_rps` fields.
  3. `L40` and `L240` attribute all of `Exp 07/10/11` to `"Brando's macOS machine"`, whereas [experiments/11_.../RESULTS.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/RESULTS.md#L6) ran on `SNAP skampere3 NVIDIA B200` (a separate Linux host from `skampere2` x86_64).
- **Exact current lines (`L31`, `L36`, `L40`, `L43`, `L240`):**
  - `L31`: ``  - Exp 07 (gate-named `RPS`/`CE`/`TVD`/`ATI_cal_rps`): `204/240` fields over tolerance, max `1.93e-07` (`luna6h|R4` `CE`). `RPS` max `3.6e-08` (from an ad-hoc run; see the provenance note under "Cause").``
  - `L36`: ``- **Cause (probable; probe log not kept):** the probe values in this bullet and its sub-bullets (the `OPENBLAS_CORETYPE` runs, the AVX-512 dispatch runs and the `scipy 1.18.1` run), the `RPS` max `3.6e-08` above and the macOS gate value `3.3e-16` in Caveat 1 come from ad-hoc runs whose log was not kept. They are in no file shipped with this experiment and cannot be re-checked from this folder; only the gate numbers recorded in `results/alignment_gate.json` and `results/summary.json` can. On this one host, the `ctl|count_ratio` value changes when only the OpenBLAS kernel changes, as reported from those ad-hoc runs:``
  - `L40`: ``  - So the committed (Mac-built) values cannot be reproduced bit-for-bit on Linux x86. This is floating-point platform dependence of the optimizer stop point, not an input change (every input pin matched).``
  - `L43`: ``  - The tightest interval bound (`luna6h|H2` `ΔRPS` upper bound `+2.5e-06`) is about `70×` the `3.6e-08` per-item drift (ad-hoc figure, log not kept).``
  - `L240`: ``   - (a) Rerun `scripts/analysis.py` on the platform that produced Exp 07/10/11 (Brando's macOS machine), where the internal Exp 07 gate passed at `3.3e-16` (value from an ad-hoc run, log not kept; whether Exp 10/11 also reproduce there is unknown).``
- **Exact replacement text:**
  - `L31`: ``  - Exp 07 (gate-named `RPS`/`CE`/`TVD`/`ATI_cal_rps`): `204/240` fields over tolerance, max `1.93e-07` (`luna6h|R4` `CE`); across the `29` estimable `LORO` configurations, max `RPS` drift is `3.60e-08` (`summary.json` `loro_paired.checks.judge_mean_vs_committed_max_abs_diff = 3.597e-08`).``
  - `L36`: ``- **Cause (probable; kernel-probe log not kept):** the `OPENBLAS_CORETYPE`, AVX-512 dispatch, and `scipy 1.18.1` kernel-probe values in the three sub-bullets below come from ad-hoc shell probes whose log was not kept (all gate and `LORO` drift numbers above are recorded in `results/alignment_gate.json` and `results/summary.json`). On `skampere2`, `ctl|count_ratio` `ce_cal_all5_rps` changes when only the OpenBLAS kernel changes:``
  - `L40`: ``  - So the committed values (built on macOS for Exp 07/10 and `skampere3` for Exp 11) do not reproduce within `1e-9` on `skampere2` Linux x86_64. This is floating-point platform/BLAS dependence of the L-BFGS-B stop point, not an input change (every input pin matched).``
  - `L43`: ``  - The tightest interval bound (`luna6h|H2` `ΔRPS` upper bound `+2.5e-06`) is `69×` the `3.60e-08` max `LORO`-set `RPS` drift (`summary.json` `loro_paired.checks.judge_mean_vs_committed_max_abs_diff`).``
  - `L240`: ``   - (a) Rerun on the originating platforms (Exp 07's committed `summary.json` records `alignment.gate_a1_e68_max_abs_diff = 3.33e-16`, whereas Exp 11 ran on SNAP `skampere3` B200, so a single host may still not satisfy `1e-9` across all three simultaneously).``

---

### Defect 3 — Stale pre-commit "no git history" warning left in committed `results.md`
- **Location:** [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md#L4-L5), lines `4–5`.
- **Hash impact:** Changes file hash of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md`.
- **Why it is wrong:** Experiment 12 is committed on `origin/main` (`730f007`), full git history is present, and `git diff 94f781e 730f007 -- experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/PREREG.md` is empty. Saying "this copy of the experiment folder has no git history" is false in the committed repository.
- **Exact current lines (`L4–L5`):**
  ```markdown
  **Preregistration:** [PREREG.md](PREREG.md) (committed at `94f781e` before any run; not edited)
  **Before commit:** this copy of the experiment folder has no git history, so "committed at `94f781e`" and "not edited" are not checkable here. Whoever commits must first confirm that `PREREG.md` is byte-identical to the version at commit `94f781e`.
  ```
- **Exact replacement text:**
  ```markdown
  **Preregistration:** [PREREG.md](PREREG.md) (committed at `94f781e` before any run; verified byte-identical at `730f007` via `git diff 94f781e HEAD -- experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/PREREG.md`)
  ```

---

### Defect 4 — Repo terminology violations (`"thesis"` alone, `"cells"`, `"arms"`, and bare `"judges"`/`"judge"`)
- **Location:** [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md#L42-L244), lines `42`, `49`, `113`, `220`, and `244` (and matching takeaway cell in [experiments/README.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/README.md#L10), line `10`).
- **Hash impact:** Changes file hashes of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md` and `experiments/README.md`.
- **Why it is wrong:** `AGENTS.md` mandates `"Say 'scientific thesis' or 'written thesis', never 'thesis' alone"` and `"say 'solver agent', 'solver LLM', 'judge agent', 'judge LLM'"`, and `scientific-terminology` / `assistant` skills forbid `"cell"` and `"arm"` in research prose. `L49` writes `"the thesis"`, `"4 prospective judges"`, and `"frontier judges' win"`; `L42` writes `"75 MAE cells"`; `L113` and `L220` write `"Excluded partial arms"` and `"6 prospective arms"`; `L244` writes `"four judges"` and `"One judge"`.
- **Exact current lines & exact replacement text:**
  - `results.md:42`
    - Current: ``  - **Sensitivity:** rerunning the whole meta-prediction pipeline on the host-recomputed (drifted) values changes no verdict. The max `|ΔMAE|` across all `75` MAE cells is `7.2e-08`, and the closest verdict margin is `≥ 3.8e-4`.``
    - Replacement: ``  - **Sensitivity:** rerunning the whole meta-prediction pipeline on the host-recomputed (drifted) values changes no verdict. The max `|ΔMAE|` across all `75` MAE table entries is `7.2e-08`, and the closest verdict margin is `≥ 3.8e-4`.``
  - `results.md:49`
    - Current: ``**Short collaborator message:** "Exp 12 (`$0`, CPU): `ATI_cal_rps` beats naive constants on Exp 07 test but does not beat them on the 4 prospective judges (`0.0200` vs `0.0197` / `0.0147`; the point rule fires, but the paired CI vs `CONST_mean_tv` is [-0.0162, +0.0176] and `n = 4` is descriptive). Per the prereg rule this is labelled falsified; the prereg-prescribed scoping of the thesis to rank-ordering is not itself tested here. The frontier judges' win over human `LORO` survives paired intervals. All verdicts are provisional because the `1e-9` alignment gate failed on Linux from optimizer float drift (≤ `2e-7`); no verdict moves under that drift."``
    - Replacement: ``**Short collaborator message:** "Exp 12 (`$0`, CPU): `ATI_cal_rps` beats naive constants on Exp 07 test but does not beat them on the 4 prospective judge LLMs (`0.0200` vs `0.0197` / `0.0147`; the point rule fires, but the paired CI vs `CONST_mean_tv` is [-0.0162, +0.0176] and `n = 4` is descriptive). Per the prereg rule this is labelled falsified; the prereg-prescribed scoping of the written thesis to rank-ordering is not itself tested here. The frontier judge LLMs' win over human `LORO` survives paired intervals. All verdicts are provisional because the `1e-9` alignment gate failed on Linux from optimizer float drift (≤ `2e-7` on gate-named fields); no verdict moves under that drift."``
  - `results.md:113`
    - Current: ``Excluded partial arms (preregistered `≥ 95%` completeness gate; never in the `n = 4` pool): `grok-4.7` (`medium`, Grok CLI, `personal-grok`, `135/603 = 22.4%`) and `microsoft/phi-4` (greedy, vLLM `v0.21.0`, `skampere3` B200, `20/603 = 3.3%`, `16384`-token context overflow).``
    - Replacement: ``Excluded partial judge LLM configurations (preregistered `≥ 95%` completeness gate; never in the `n = 4` pool): `grok-4.7` (`medium`, Grok CLI, `personal-grok`, `135/603 = 22.4%`) and `microsoft/phi-4` (greedy, vLLM `v0.21.0`, `skampere3` B200, `20/603 = 3.3%`, `16384`-token context overflow).``
  - `results.md:220`
    - Current: ``All `60` Exp 07 units and all `6` prospective arms are listed in [completeness_audit.csv](results/completeness_audit.csv):``
    - Replacement: ``All `60` Exp 07 configurations and all `6` prospective judge LLM configurations are listed in [completeness_audit.csv](results/completeness_audit.csv):``
  - `results.md:244`
    - Current: ``2. **`n = 4` prospective.** The prospective verdict rests on four judges from three labs. One judge, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, is anti-correlated with humans (`Spearman -0.2256`) and contributes `|err| = 0.0500`. Leave-one-out subsets swing `MAE(ATI_cal_rps)` from `0.0067` to `0.0334` (Table 6b). The minimum attainable exact sign-flip `p` is `0.125`.``
    - Replacement: ``2. **`n = 4` prospective.** The prospective verdict rests on four judge LLMs from three labs. One judge LLM, `Qwen/Qwen3-Coder-30B-A3B-Instruct`, is anti-correlated with humans (`Spearman -0.2256`) and contributes `|err| = 0.0500`. Leave-one-out subsets swing `MAE(ATI_cal_rps)` from `0.0067` to `0.0334` (Table 6b). The minimum attainable exact sign-flip `p` is `0.125`.``

---

### Defect 5 — Text-marker collisions and right-border label overflow in `fig2_prospective_pred_vs_actual.png`
- **Location:** [scripts/analysis.py](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/scripts/analysis.py#L1276-L1284), lines `1276–1284`, and rendered [fig2_prospective_pred_vs_actual.png](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/fig2_prospective_pred_vs_actual.png).
- **Hash impact:** Changes file hashes of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/scripts/analysis.py` and `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/fig2_prospective_pred_vs_actual.png`.
- **Why it is wrong:** Using a fixed `xytext=(4, 4)` offset on every point causes (a) `claude-opus-5-5` in the `RPS` and `CE` panels to draw straight across the green `CONST_median_q` diamond marker at `Qwen/Qwen3.6-27B`'s x-coordinate, and (b) `Qwen/Qwen3-Coder-30B-A3B-Instruct` to overflow outside the right axis boundary in all 3 panels while crossing the `y = x` line in `RPS` and `CE`.
- **Exact current lines (`scripts/analysis.py:1276–1284`):**
  ```python
        pad = 0.05 * (hi - lo)
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color=TEXT_SECONDARY, linewidth=1.0, linestyle="--", label="y = x")
        for p in PREDICTORS:
            ax.scatter([u[f"actual_{m}"] for u in units], [u[f"pred_{p}_{m}"] for u in units], s=46, marker=markers[p],
                       color=COLORS[p], edgecolor=SURFACE, linewidth=1.5, label=f"{p}_{m}", zorder=3)
        for u in units:
            ax.annotate(u["unit"], (u[f"actual_{m}"], u[f"pred_ATI_cal_{m}"]), fontsize=6.5, color=TEXT_SECONDARY,
                        xytext=(4, 4), textcoords="offset points")
  ```
- **Exact replacement text:**
  ```python
        pad = 0.08 * (hi - lo)
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color=TEXT_SECONDARY, linewidth=1.0, linestyle="--", label="y = x")
        for p in PREDICTORS:
            ax.scatter([u[f"actual_{m}"] for u in units], [u[f"pred_{p}_{m}"] for u in units], s=46, marker=markers[p],
                       color=COLORS[p], edgecolor=SURFACE, linewidth=1.5, label=f"{p}_{m}", zorder=3)
        offsets = {
            "gpt-6-astra": (-6, 6, "right"),
            "claude-opus-5-5": (0, -10, "center"),
            "Qwen/Qwen3.6-27B": (6, -3, "left"),
            "Qwen/Qwen3-Coder-30B-A3B-Instruct": (-6, -8, "right"),
        }
        for u in units:
            dx, dy, ha = offsets.get(u["unit"], (4, 4, "left"))
            short = u["unit"].replace("Qwen/", "")
            ax.annotate(short, (u[f"actual_{m}"], u[f"pred_ATI_cal_{m}"]), fontsize=6.5, color=TEXT_SECONDARY,
                        xytext=(dx, dy), textcoords="offset points", ha=ha)
  ```

---

### Defect 6 — Hardcoded `/lfs/skampere2/0/brando9` in `scripts/analysis.py` causes `1 skipped` test (`30/31`, not `31/31`) and breaks Gate 0 on `skampere1`
- **Location:** [scripts/analysis.py](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/scripts/analysis.py#L51-L61), lines `51–61` (interacting with [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md#L6), line `6`, and `## Reproduce` lines `253–258`).
- **Hash impact:** Changes file hash of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/scripts/analysis.py`.
- **Why it is wrong:** [PREREG.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/PREREG.md#L57-L65) pins `/lfs/skampere1/0/brando9/...` (where `veribench_e39`, `cert-judge_e39`, and `cert-judge_e42` exist on `skampere1`), whereas `scripts/analysis.py:52` hardcodes `HOST_ROOT = Path("/lfs/skampere2/0/brando9")`. On `skampere1`, `/lfs/skampere2` is not mounted, so `pytest` runs **`30 passed, 1 skipped`** (`test_harvest_manifest_matches_shell_recipe` skipped, contradicting `results.md:6` `` `31/31` pass ``) and running `scripts/analysis.py` per `results.md:257` aborts at Gate 0.
- **Exact current lines (`scripts/analysis.py:51–53`):**
  ```python
  # Host paths (skampere2 mirrors skampere1 byte-identically under the same relative layout).
  HOST_ROOT = Path("/lfs/skampere2/0/brando9")
  ITEMS_JSONL = HOST_ROOT / "veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl"
  ```
- **Exact replacement text:**
  ```python
  # Host paths (auto-select skampere1 or skampere2 mirror under the same relative layout, or EXP12_HOST_ROOT override).
  import os
  HOST_ROOT = next(
      (p for p in (Path(os.environ["EXP12_HOST_ROOT"]) if "EXP12_HOST_ROOT" in os.environ else None,
                   Path("/lfs/skampere1/0/brando9"), Path("/lfs/skampere2/0/brando9"))
       if p is not None and p.is_dir()),
      Path("/lfs/skampere1/0/brando9"),
  )
  ITEMS_JSONL = HOST_ROOT / "veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl"
  ```

---

### Defect 7 — `README.md` still reports pre-run status (`preregistered ... awaiting Stage 1 QA`) and omits links to `results.md`
- **Location:** [README.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/README.md#L4-L13), lines `4` and `13`.
- **Hash impact:** Changes file hash of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/README.md`.
- **Why it is wrong:** `README.md:4` states that the experiment has not been run yet (`awaiting Stage 1 QA & commit before execution`) and `README.md:13` lists `results.md` under `Planned outputs (Stage 2)` without clickable links, contradicting [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md) and [experiments/README.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/README.md#L10) (`done, provisional`).
- **Exact current lines (`README.md:4` and `README.md:12–13`):**
  ```markdown
  **Status:** preregistered (`PREREG.md` written before any run; awaiting Stage 1 QA & commit before execution)
  ```
  ```markdown
  - **Preregistration:** [`PREREG.md`](PREREG.md)
  - **Planned outputs (Stage 2):** `scripts/analysis.py`, `tests/test_exp12.py`, `results/summary.json`, CSV tables (`RPS`, `CE`, `TVD` first; `Spearman`, `Pearson`, and `ICC(A,1)` secondary), figures (`ax.grid(True)`), and `results.md`.
  ```
- **Exact replacement text:**
  ```markdown
  **Status:** done, provisional (`H12-ati-vs-naive` falsified, `H12-ati-vs-corr` mixed, `H12-loro-paired` supported; `1e-9` alignment gate failed on `skampere2` Linux from L-BFGS-B float drift `<= 1.93e-7` on gate-named fields, with no verdict change under host-recomputed values)
  ```
  ```markdown
  - **Preregistration:** [`PREREG.md`](PREREG.md) (committed at `94f781e` before any run)
  - **Results & artifacts:** [`results.md`](results.md) · [`scripts/analysis.py`](scripts/analysis.py) · [`tests/test_exp12.py`](tests/test_exp12.py) · [`results/summary.json`](results/summary.json) · [`results/alignment_gate.json`](results/alignment_gate.json)
  ```

---

### Defect 8 — Five shipped CSV artifacts in `results/` are not linked from their corresponding tables in `results.md`
- **Location:** [results.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md#L104-L184), lines `104`, `117`, `161`, and `184`.
- **Hash impact:** Changes file hash of `experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results.md`.
- **Why it is wrong:** Tables `1`, `2`, `6b`, and the completeness audit link to their backing CSVs, whereas Tables `3`, `4`, `5`, and `6a` (`L184`) omit links to [prospective_judges.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/prospective_judges.csv), [meta_prediction_per_unit.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/meta_prediction_per_unit.csv), [loro_paired.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/loro_paired.csv), [ati9_prospective.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/ati9_prospective.csv), and [lomfo_folds_infold_refit.csv](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/results/lomfo_folds_infold_refit.csv). *(Note: `results.md` is lowercase because [PREREG.md](file:///lfs/skampere1/0/brando9/at3816/cit/experiments/12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026/PREREG.md#L93-L94) fixed lowercase `results.md`; keep `results.md` intact to honor `PREREG.md`.)*
- **Exact current lines & exact replacement text:**
  - `results.md:104`
    - Current: ``Signed error = predicted − actual held-out `CE_fit` `RPS` (`all5`, `45/45` held-out items for all four). Actual `RPS`/`CE`/`TVD` and the secondary columns are the committed Exp 10 / Exp 11 values.``
    - Replacement: ``Signed error = predicted − actual held-out `CE_fit` `RPS` (`all5`, `45/45` held-out items for all four). Actual `RPS`/`CE`/`TVD` and the secondary columns are the committed Exp 10 / Exp 11 values ([prospective_judges.csv](results/prospective_judges.csv), [meta_prediction_per_unit.csv](results/meta_prediction_per_unit.csv)).``
  - `results.md:117`
    - Current: `` `2,000`-draw task-cluster percentile bootstrap 95% CIs and `2,000`-draw item-weighted task-cluster sign-flip `p` (both use a fresh `np.random.default_rng(20261201)`). Per-item `LORO` is the smoothed (`α = 0.5`) leave-one-rater-out loss averaged over the item's `m_i` raters, paired with the judge's loss on the same item; on `42/45` or `44/45` slices the `LORO` mean is the matched one. `TVD` is shown for the judge only: single-rater point-mass `LORO` `TVD` is not comparable (Exp 07 Amendment 1).``
    - Replacement: `` `2,000`-draw task-cluster percentile bootstrap 95% CIs and `2,000`-draw item-weighted task-cluster sign-flip `p` (both use a fresh `np.random.default_rng(20261201)`; full rows in [loro_paired.csv](results/loro_paired.csv)). Per-item `LORO` is the smoothed (`α = 0.5`) leave-one-rater-out loss averaged over the item's `m_i` raters, paired with the judge configuration's loss on the same item; on `42/45` or `44/45` slices the `LORO` mean is the matched one. `TVD` is shown for the judge configuration only: single-rater point-mass `LORO` `TVD` is not comparable (Exp 07 Amendment 1).``
  - `results.md:161`
    - Current: `` `f9 = [1-V_ms, 1-V_weak, 1-V_vac, 1-V_overc, 1-V_fmt, 1-V_rep_crit, 1-V_ord, 1-V_verb_crit, 1-V_rn]`. CIs come from a `2,000`-draw **joint** task-cluster bootstrap over the union of the `25` tasks that any axiom touches (`24` gold-probe tasks plus `15` held-out factorial tasks, overlapping in `14`), item-weighted within each axiom; `2000/2000` draws were finite. Deterministic controls have `ATI_9_min = 0.0000`: they were never probed for `V_ord`, `V_verb_crit`, or `V_rn`, but their `6`-axiom `ATI_min = 0.0000`, and the minimum over a superset cannot exceed it.``
    - Replacement: `` `f9 = [1-V_ms, 1-V_weak, 1-V_vac, 1-V_overc, 1-V_fmt, 1-V_rep_crit, 1-V_ord, 1-V_verb_crit, 1-V_rn]` ([ati9_prospective.csv](results/ati9_prospective.csv)). CIs come from a `2,000`-draw **joint** task-cluster bootstrap over the union of the `25` tasks that any axiom touches (`24` gold-probe tasks plus `15` held-out factorial tasks, overlapping in `14`), item-weighted within each axiom; `2000/2000` draws were finite. Deterministic controls have `ATI_9_min = 0.0000`: they were never probed for `V_ord`, `V_verb_crit`, or `V_rn`, but their `6`-axiom `ATI_min = 0.0000`, and the minimum over a superset cannot exceed it.``
  - `results.md:184`
    - Current: ``- The in-fold `ATI_cal_rps` refits reproduce the Exp 07 `part_b.lomfo_folds` reference exactly in `6/6` folds (same `λ`, same per-fold Spearman).``
    - Replacement: ``- The in-fold `ATI_cal_rps` refits reproduce the Exp 07 `part_b.lomfo_folds` reference exactly in `6/6` folds (same `λ`, same per-fold Spearman; [lomfo_folds_infold_refit.csv](results/lomfo_folds_infold_refit.csv)).``

---

**Suggested follow-up task ("Apply Exp 12 QA fixes 1–8 and verify 31/31 tests"):** *Suggestion:* `claude-sonnet-4-6` + `medium` effort + `Claude Code CLI` (`vals-claude` or `stanford-claude` lane).

TLDR-end: [correlation-is-not-trust: Exp 12 read-only QA] Verdict is FIX: all RPS/CE/TVD/Spearman/Pearson/ICC numbers, preregistered verdicts (`falsified`, `mixed`, `supported` provisional), and LORO counts (`2/4`, `17/24`, `22/24`) match `summary.json` and the CSVs (`30 passed, 1 skipped` in pytest), with 8 surgical fixes needed for missing `ATI_equal (6)` CIs in Table 5, `3.3e-16`/`3.6e-08` provenance notes, a stale pre-commit banner, terminology (`thesis`/`cells`/`arms`/bare `judges`), `fig2` label overlaps, `skampere1` `HOST_ROOT` fallback, and `README.md`/CSV links.
