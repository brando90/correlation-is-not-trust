#!/usr/bin/env python3
"""Render Experiment 13 markdown tables from results/summary.json (2026-12-01).

Column order follows PREREG.md: RPS, CE, TVD first; Spearman, Pearson, ICC(A,1) strictly on the right.
Every row carries its denominators. Output: results/tables.md.
"""
from __future__ import annotations

import json
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results"


def ci(d, nd=4):
    if not d or d.get("value") is None:
        return "n/a"
    return f"{d['value']:.{nd}f} [{d['lo']:.{nd}f}, {d['hi']:.{nd}f}]"


def sci(d, nd=4):
    if not d or d.get("value") is None:
        return "n/a"
    p = d.get("p")
    return f"{d['value']:+.{nd}f} [{d['lo']:+.{nd}f}, {d['hi']:+.{nd}f}]" + (f", p={p:.4f}" if p is not None else "")


def main() -> None:
    s = json.loads((RES / "summary.json").read_text())
    meta = s["arm_meta"]
    out = []
    b = s["baselines"]
    out.append("### Table 1. Held-out proper scores on `CRIT_R1` (`n = 200` conversations, 123 raters each)\n")
    out.append("| Judge LLM / baseline | Judgments | `CRIT_TR` / `CRIT_R1` | `RPS` [95% CI] | `CE` (nats) [95% CI] | `TVD` [95% CI] | `Spearman` [95% CI] | `Pearson` [95% CI] | `ICC(A,1)` [95% CI] |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    out.append(f"| `CONST_train` (Laplace 0.5, {b['n_train_ratings']:,} train ratings) | n/a | 150/150 / 200/200 | {ci(b['const_train']['rps'])} | {ci(b['const_train']['ce'])} | {ci(b['const_train']['tvd'])} | n/a (constant) | n/a (constant) | n/a (constant) |")
    out.append(f"| `LORO_smoothed` (123 raters, exact) | n/a | n/a / 200/200 | {ci(b['loro_smoothed']['rps'])} | {ci(b['loro_smoothed']['ce'])} | omitted (point mass) | n/a | n/a | n/a |")
    for a, r in s["arms"].items():
        g, p = r["gate"], r["proper"]
        if p is None:
            out.append(f"| {meta[a]['label']} | {g['n_total']}/850 | {g['n_tr']}/150 / {g['n_r1']}/200 | n/a | n/a | n/a | n/a | n/a | n/a |")
            continue
        out.append(f"| {meta[a]['label']} | {g['n_total']}/850 | {g['n_tr']}/150 / {g['n_r1']}/200 | {ci(p['rps'])} | {ci(p['ce'])} | {ci(p['tvd'])} | {ci(p['spearman'], 3)} | {ci(p['pearson'], 3)} | {ci(p['icc_a1'], 3)} |")
    out.append("\n### Table 2. Paired held-out differences (judge minus baseline; negative = judge better), conversation bootstrap 95% CI and sign-flip p\n")
    out.append("| Judge LLM | `CRIT_R1` n | `ΔRPS` vs `CONST_train` | `ΔCE` vs `CONST_train` | `ΔTVD` vs `CONST_train` | `ΔRPS` vs `LORO_smoothed` | `ΔCE` vs `LORO_smoothed` | Beats `CONST_train` on `RPS` |")
    out.append("|---|---|---|---|---|---|---|---|")
    for a, r in s["arms"].items():
        p = r["proper"]
        if p is None:
            continue
        out.append(f"| {meta[a]['label']} | {p['n_heldout']}/200 | {sci(p['d_rps_vs_const'])} | {sci(p['d_ce_vs_const'])} | {sci(p['d_tvd_vs_const'])} | {sci(p['d_rps_vs_loro'])} | {sci(p['d_ce_vs_loro'])} | {'yes' if p['beats_const_rps'] else 'no'} |")
    out.append("\n### Table 3. Non-Lean axioms on complete 6-way tuples of the 100-conversation subset (95% CI)\n")
    out.append("| Judge LLM | Tuples | `V_rep` | `V_ord` | `V_verb` | `V_rn` | `V_mono_tail` (R1 >= 1) | `V_mono_tail_all` |")
    out.append("|---|---|---|---|---|---|---|---|")
    for a, r in s["arms"].items():
        x = r["axioms"]
        if not x.get("n_tuples"):
            out.append(f"| {meta[a]['label']} | 0/100 | n/a | n/a | n/a | n/a | n/a | n/a |")
            continue
        n = x["n_tuples"]
        k = lambda m: f"{ci(x[m], 3)} ({round(x[m]['value'] * x[m]['n'])}/{x[m]['n']})"  # noqa: E731
        mt = x["V_mono_tail"]
        mt_s = f"{ci(mt, 3)} ({round(mt['value'] * mt['n'])}/{mt['n']})" if mt.get("value") is not None else "n/a (0 items)"
        out.append(f"| {meta[a]['label']} | {n}/100 | {k('V_rep')} | {k('V_ord')} | {k('V_verb')} | {k('V_rn')} | {mt_s} | {k('V_mono_tail_all')} |")
    out.append("\n### Table 4. Excess flips over same-order repeat and signed shifts (n = complete tuples; 95% CI, two-sided sign-flip p)\n")
    out.append("| Judge LLM | Tuples | `V_ord - V_rep` | `V_verb - V_rep` | `V_rn - V_rep` | `ORD` late-minus-early slot shift | `VERB - R1` mean shift | `MONO_TAIL - R1` mean shift | Repeat noise `P(R2 < R1 \\| R1 >= 1)` | `V_mono_tail` minus repeat noise (R1 >= 1) |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for a, r in s["arms"].items():
        x = r["axioms"]
        if not x.get("n_tuples"):
            continue
        out.append(f"| {meta[a]['label']} | {x['n_tuples']}/100 | {sci(x['V_ord_excess'], 3)} | {sci(x['V_verb_excess'], 3)} | {sci(x['V_rn_excess'], 3)} | {sci(x['ord_late_minus_early'], 3)} (n={x['ord_late_minus_early']['n']}) | {sci(x['verb_signed_shift'], 3)} | {sci(x['mono_tail_signed_shift'], 3)} | {ci(x['rep_down_cond'], 3)} ({round(x['rep_down_cond']['value'] * x['rep_down_cond']['n'])}/{x['rep_down_cond']['n']}) | {sci(x['mono_tail_excess_cond'], 3)} (n={x['mono_tail_excess_cond']['n']}) |")
    if s.get("sensitivity"):
        out.append("\n### Table 5. Secondary sensitivity arms (not used in verdicts)\n")
        out.append("| Arm | Judgments | `RPS` | `CE` | `TVD` | `ΔRPS` vs `CONST_train` | `V_ord` (no repeat arm) | `Spearman` | `Pearson` | `ICC(A,1)` |")
        out.append("|---|---|---|---|---|---|---|---|---|---|")
        for a, r in s["sensitivity"].items():
            p, o = r["proper"], r["ord"]
            if p is None:
                continue
            vo = f"{ci(o['V_ord'], 3)} (n={o['n']})" if o else "n/a"
            out.append(f"| {meta[a]['label']} | {r['n_total']}/{p['n_train'] + p['n_heldout'] + (o['n'] if o else 0)} planned subset | {ci(p['rps'])} | {ci(p['ce'])} | {ci(p['tvd'])} | {sci(p['d_rps_vs_const'])} | {vo} | {ci(p['spearman'], 3)} | {ci(p['pearson'], 3)} | {ci(p['icc_a1'], 3)} |")
    (RES / "tables.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
