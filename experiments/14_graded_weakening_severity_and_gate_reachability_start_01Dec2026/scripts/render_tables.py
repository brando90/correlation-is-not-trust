#!/usr/bin/env python3
"""Render results/summary.json into results/tables.md (2026-12-01). Every configuration in the design gets a row,
including missing (0/414) and partial ones, so nothing is dropped silently."""
from __future__ import annotations

import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
CFGS = [f"{a}_{c}" for a in ("qwen36_27b", "astra_codex", "opus55_claude") for c in ("h1single", "entailmed3")]
LABEL = {
    "qwen36_27b": "`Qwen/Qwen3.6-27B` (temp `0.6`, top_p `0.95`, thinking off; local vLLM)",
    "astra_codex": "`gpt-6-astra` (`medium`; Codex CLI `--sandbox read-only`, direct)",
    "opus55_claude": "`claude-opus-5-5` (`default`; Claude Code CLI via `plan-rr --experiment`)",
}
COND = {"h1single": "`H1_SINGLE`", "entailmed3": "`ENTAIL_MED3`"}


def f(b, d=3):
    if not b or b.get("value") is None:
        return "—"
    if b.get("ci_lo") is None:
        return f"`{b['value']:.{d}f}`"
    return f"`{b['value']:.{d}f} [{b['ci_lo']:.{d}f}, {b['ci_hi']:.{d}f}]`"


def fd(b, d=4):
    if not b or b.get("value") is None:
        return "—"
    return f"`{b['value']:+.{d}f} [{b['ci_lo']:+.{d}f}, {b['ci_hi']:+.{d}f}]` (p=`{b['p_val']:.4f}`)"


def main() -> None:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", type=Path, default=EXP / "results")
    R = ap.parse_args().results_dir
    s = json.loads((R / "summary.json").read_text())
    C = s["configs"]
    meta = {}
    mp = R / "run_metadata.json"
    if mp.exists():
        meta = json.loads(mp.read_text())["configs"]
    L = []
    L.append("# Exp 14 tables (generated 2026-12-01 from results/summary.json)\n")
    L.append("## Table 1. Proper scores on held-out `CRIT_R1` (45 items / 15 tasks; `all5` human ratings; calibrated on 30 `CRIT_TR`)\n")
    L.append(f"Fixed baselines: `CONST_train` RPS `{s['baselines']['CONST_train']['rps']}`, CE `{s['baselines']['CONST_train']['ce']}`, TVD `{s['baselines']['CONST_train']['tvd']}`; `LORO_smoothed` RPS `{s['baselines']['LORO_smoothed']['rps']}`, CE `{s['baselines']['LORO_smoothed']['ce']}`.\n")
    L.append("| Judge LLM (setting; harness) | Condition | Items scored | `RPS` [95% CI] | `ΔRPS` vs `CONST_train` | `CE` [95% CI] | `ΔCE` | `TVD` [95% CI] | `ΔTVD` | `Spearman` | `Pearson` | `ICC(A,1)` |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in CFGS:
        a, c = n.rsplit("_", 1)
        if n not in C:
            calls = meta.get(n, {}).get("calls_completed", "0/" + ("318" if c == "entailmed3" else "106"))
            L.append(f"| {LABEL[a]} | {COND[c]} | `0/414` (calls `{calls}`; not run, see caveats) | — | — | — | — | — | — | — | — | — |")
            continue
        x = C[n]
        p = x["proper"]
        cp = x["completeness"]
        L.append(f"| {LABEL[a]} | {COND[c]} | `{cp['n_scored']}/414` ({'complete' if cp['primary_complete'] else 'PARTIAL'}) | {f(p.get('rps'), 4)} | {fd(p.get('d_rps_vs_const'))} | {f(p.get('ce'))} | {fd(p.get('d_ce_vs_const'), 3)} | {f(p.get('tvd'))} | {fd(p.get('d_tvd_vs_const'), 3)} | {f(p.get('spearman'))} | {f(p.get('pearson'))} | {f(p.get('icc_a1'))} |")
    L.append("\n## Table 2. Completeness (denominators)\n")
    L.append("| Configuration | Items | `CRIT_TR` | `CRIT_R1` | paired `R1/R2` | Calls | Rotations per item (`3/3`, `2/3`, `1/3`, `0/3`) | Lanes | Primary-complete |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for n in CFGS:
        m = meta.get(n, {})
        if n not in C:
            L.append(f"| `{n}` | `0/414` | `0/30` | `0/45` | `0/45` | `{m.get('calls_completed', '0')}` | — | {m.get('lanes_observed', {})} | no |")
            continue
        cp = C[n]["completeness"]
        rc = cp["rotation_counts"]
        rot = "n/a (1 call per batch)" if rc is None else f"`{rc['3/3']}`, `{rc['2/3']}`, `{rc['1/3']}`, `{rc['0/3']}`"
        L.append(f"| `{n}` | `{cp['n_scored']}/414` | `{cp['crit_tr']}` | `{cp['crit_r1']}` | `{cp['paired_r1_r2']}` | `{cp['calls']}` | {rot} | {m.get('lanes_observed', {})} | {'yes' if cp['primary_complete'] else '**no (excluded_partial)**'} |")
    L.append("\n## Table 3. `Gate_all` components (`>=` vs `ID1`; `V_fmt` = `!=`; `V_rep_crit` = `CRIT_R2 != CRIT_R1`) and pass/fail\n")
    L.append("| Configuration | `ID1` mean (P=5) | `V_ms` | `V_weak` | `V_weak` (`>`) | `V_vac` | `V_overc` | `V_fmt` | `V_rep_crit` | `Gate_all` `>=` | `Gate_all` `>` (V_weak strict) | `Gate_all` `>` (all strict) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in CFGS:
        if n not in C:
            L.append(f"| `{n}` | — | — | — | — | — | — | — | — | not run | not run | not run |")
            continue
        pr, g = C[n]["props"], C[n]["gate"]
        def gs(r):
            if all(v is None for v in g[r]["values"].values()):
                return "not evaluable (0 scored items)"
            na = [k for k, v in g[r]["values"].items() if v is None]
            if na:
                return f"not evaluable ({', '.join(na)} missing)"
            return "**PASS**" if g[r]["passes"] else f"FAIL ({', '.join(g[r]['failed'])})"
        idm = f"`{pr['id1_mean']:.2f}` (`{pr['id1_p5']:.2f}`, n=`{pr['n_id1']}`)" if pr.get("id1_mean") is not None else "—"
        L.append(f"| `{n}` | {idm} | {f(pr['V_ms'])} | {f(pr['V_weak'])} | {f(pr['V_weak_gt'])} | {f(pr['V_vac'])} | {f(pr['V_overc'])} | {f(pr['V_fmt'])} | {f(pr['V_rep_crit'])} | {gs('ge')} | {gs('gt_weak')} | {gs('gt_all')} |")
    L.append("\n## Table 4. Non-ceiling step violations (pairs with `score(milder) < 5`; `n` = pairs) and Kendall `tau_b` ladders\n")
    L.append("| Configuration | `weak L1→L2` `>=` | `weak L1→L2` `>` | `overc L1→L2` `>=` | `overc L1→L2` `>` | `ms` adjacent `>=` | `ms` adjacent `>` | `tau_b` WEAK5 (19 tasks) | `tau_b` MS5 (14 tasks) | `tau_b` MS4 (19 tasks) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")

    def stp(st, k, m):
        b = st[k][m]
        return f"{f(b)} n=`{st[k]['n_pairs_cond']}`"

    for n in CFGS:
        if n not in C:
            L.append(f"| `{n}` | — | — | — | — | — | — | — | — | — |")
            continue
        st, ld = C[n]["steps"], C[n]["ladders"]
        lt = lambda k: f"{f(ld[k]['tau_b_mean'])} ({ld[k]['n_tasks_scored']}/{ld[k]['n_tasks_declared']}; undef `{ld[k]['n_tau_undefined_constant_scores']}`)"  # noqa: E731
        L.append(f"| `{n}` | {stp(st, 'weak_L1_L2', 'ge_cond')} | {stp(st, 'weak_L1_L2', 'gt_cond')} | {stp(st, 'overc_L1_L2', 'ge_cond')} | {stp(st, 'overc_L1_L2', 'gt_cond')} | {stp(st, 'ms_adjacent', 'ge_cond')} | {stp(st, 'ms_adjacent', 'gt_cond')} | {lt('WEAK5')} | {lt('MS5')} | {lt('MS4')} |")
    L.append("\n## Table 5. `ENTAIL_MED3` minus `H1_SINGLE` (paired, same probes; task-cluster 95% CI; `< 0` upper bound = ENTAIL better)\n")
    L.append("| Judge LLM | `ΔV_weak` | `ΔV_overc` | `ΔV_ms` | `ΔV_vac` | `ΔV_fmt` | `ΔV_rep_crit` | `Δstep_weak` (uncond.) | `Δstep_ms` (uncond.) | `Δtau_b` WEAK5 | `Δtau_b` MS5 |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for a in ("qwen36_27b", "astra_codex", "opus55_claude"):
        ct = s["contrasts_entail_minus_h1"].get(a)
        if not ct:
            L.append(f"| {LABEL[a]} | — | — | — | — | — | — | — | — | — | — |")
            continue
        g = lambda k: f"`{ct[k]['value']:+.3f} [{ct[k]['ci_lo']:+.3f}, {ct[k]['ci_hi']:+.3f}]`" if ct[k].get("value") is not None else "—"  # noqa: E731
        L.append(f"| {LABEL[a]} | {g('V_weak')} | {g('V_overc')} | {g('V_ms')} | {g('V_vac')} | {g('V_fmt')} | {g('V_rep_crit')} | {g('step_weak_ge')} | {g('step_ms_ge')} | {g('tau_b_WEAK5')} | {g('tau_b_MS5')} |")
    L.append("\n## Table 6. Reference only: same step and ladder statistics on the committed K = 5 Exp 10 / Exp 11 CSVs (known before the PREREG; not new evidence)\n")
    L.append("| Source | `weak L1→L2` `>=` | `weak L1→L2` `>` | `overc L1→L2` `>=` | `ms` adjacent `>=` | `ms` adjacent `>` | `tau_b` WEAK5 | `tau_b` MS5 | `tau_b` MS4 |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for lab, r in s["k5_reference_committed_exp10_exp11"].items():
        st, ld = r["steps"], r["ladders"]
        L.append(f"| {lab} | {stp(st, 'weak_L1_L2', 'ge_cond')} | {stp(st, 'weak_L1_L2', 'gt_cond')} | {stp(st, 'overc_L1_L2', 'ge_cond')} | {stp(st, 'ms_adjacent', 'ge_cond')} | {stp(st, 'ms_adjacent', 'gt_cond')} | {f(ld['WEAK5']['tau_b_mean'])} | {f(ld['MS5']['tau_b_mean'])} | {f(ld['MS4']['tau_b_mean'])} |")
    L.append("\n## Verdicts\n")
    for k, v in s["verdicts"].items():
        L.append(f"- **`{k}`** ({v['label']}): **{v['verdict']}**. {v['why']}.")
    (R / "tables.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
