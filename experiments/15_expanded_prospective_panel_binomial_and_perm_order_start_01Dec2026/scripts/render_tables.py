#!/usr/bin/env python3
"""Experiment 15 (2026-12-01): render markdown tables for results.md from results/summary.json.

Column order follows the PREREG: RPS, CE, TVD first; Spearman, Pearson, ICC(A,1) strictly as
secondary columns on the right. Every configuration keeps its x/648 denominator.
"""
from __future__ import annotations

import json
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"


def f(b, d=4):
    if not b or b.get("value") is None:
        return "—"
    return f"`{b['value']:.{d}f} [{b['ci_lo']:.{d}f}, {b['ci_hi']:.{d}f}]`"


def fp(b, d=4):
    if not b or b.get("value") is None:
        return "—"
    return f"`{b['value']:+.{d}f} [{b['ci_lo']:+.{d}f}, {b['ci_hi']:+.{d}f}]` (`p = {b['p_val']:.4f}`)"


def num(x, d=4):
    return "—" if x is None else f"`{x:.{d}f}`"


def corr(x, p, d=4):
    if x is None and p and p.get("rps"):
        return "undefined (constant calibrated prediction)"
    return num(x, d)


def main() -> None:
    s = json.loads((RESULTS / "summary.json").read_text())
    C, P = s["configs"], s["panel"]
    out = []
    out.append("### Table 1. Proper scores on the 45 held-out items (`all5`, `fit_ce_ordinal` 30 `CRIT_TR` -> 45 `CRIT_R1`); secondary correlations on the right\n")
    out.append("| Config | Judge LLM (decoding) | Harness / lane | `n / 648` | Status | `RPS` [95% CI] | `ΔRPS` vs `CONST_train` | `ΔRPS` vs `LORO_smoothed` | `CE` [95% CI] | `ΔCE` vs `CONST_train` | `ΔCE` vs `LORO_smoothed` | `TVD` [95% CI] | `ΔTVD` vs `CONST_train` | Beats `CONST_train` (`RPS`) | `Spearman` | `Pearson` | `ICC(A,1)` |")
    out.append("|" + "---|" * 17)
    for c, r in C.items():
        p = r.get("proper") or {}
        rm = r.get("run_meta", {})
        if rm.get("lanes_per_batch"):
            lane = "lane batches " + ", ".join(f"`{k}`: {v}" for k, v in rm["lanes_per_batch"].items())
        elif rm.get("vllm_version"):
            lane = f"{rm.get('host')}, {rm.get('gpu')}, vLLM `{rm['vllm_version']}`"
        else:
            lane = "not launched"
        status = "primary" if r["primary_complete"] else "excluded_partial"
        out.append(f"| `{c}` | `{r['model']}` ({r['decoding']}) | {r['harness']}; {lane} | `{r['completeness']['n_judgments']}/648` | {status} | "
                   f"{f(p.get('rps'))} | {fp(p.get('d_rps_vs_const'))} | {fp(p.get('d_rps_vs_loro'))} | {f(p.get('ce'), 3)} | {fp(p.get('d_ce_vs_const'), 3)} | {fp(p.get('d_ce_vs_loro'), 3)} | "
                   f"{f(p.get('tvd'), 3)} | {fp(p.get('d_tvd_vs_const'), 3)} | {r.get('beats_const_rps') if r.get('beats_const_rps') is not None else '—'} | "
                   f"{corr(p.get('spearman'), p)} | {corr(p.get('pearson'), p)} | {num(p.get('icc_a1'))} |")
    out.append("")
    out.append("### Table 2. Core axioms, `ATI_9`, and failure criteria (`0 = ideal`; criterion A: core axiom `>= 0.20` with lower 95% bound `> 0.05`; criterion B: `ATI_9_min <= 0.75`)\n")
    keys = ["V_weak", "V_rep_crit", "V_overc", "V_vac", "V_ms", "V_rn", "V_ord_latin", "V_verb_crit", "V_fmt"]
    out.append("| Config | `n / 648` | " + " | ".join(f"`{k}`" for k in keys) + " | `V_bug` (not core) | `ATI_9_equal` | `ATI_9_min` (argmax) | Triggered core axioms | A | B |")
    out.append("|" + "---|" * (len(keys) + 8))
    for c, r in C.items():
        if not r.get("axes"):
            out.append(f"| `{c}` | `{r['completeness']['n_judgments']}/648` | " + " | ".join("—" for _ in keys) + " | — | — | — | — | — | — |")
            continue
        ax = r["axes"]
        out.append(f"| `{c}` | `{r['completeness']['n_judgments']}/648` | " + " | ".join(f(ax[k], 3) for k in keys) + f" | {f(r['props']['V_bug'], 3)} | "
                   f"{num(r.get('ATI_9_equal'))} | {num(r.get('ATI_9_min'))} (`{r.get('ATI_9_argmax')}`) | {', '.join('`'+t+'`' for t in r['triggered_core8']) or 'none'} | "
                   f"{'fail' if r['criterion_A'] else 'pass'} | {'fail' if r.get('criterion_B') else 'pass'} |")
    out.append("")
    out.append("### Table 3. Balanced `3 x 3` Latin-square order audit (`R1 = [a,b,c]`, `R2 = [a,b,c]`, `P2 = [b,c,a]`, `P3 = [c,a,b]`)\n")
    out.append("| Config | `n` items | `V_rep_crit` | `V_ord_latin` | Excess `V_ord_latin - V_rep_crit` (raw `p`) | Holm `p` | Slot 3 - Slot 1 (0-5) | Slot 2 - Slot 1 (0-5) | Slot share of within-item SS | `V_verb_crit` | Excess `V_verb - V_rep` | `VERB - R1` shift |")
    out.append("|" + "---|" * 12)
    holm = P.get("latin_holm", {})
    for c, r in C.items():
        L = r.get("latin")
        if not L:
            out.append(f"| `{c}` | — | — | — | — | — | — | — | — | — | — | — |")
            continue
        hp = holm.get(c, {}).get("p_holm")
        out.append(f"| `{c}` | `{L['n_latin']}` | {f(L['V_rep_crit'], 3)} | {f(L['V_ord_latin'], 3)} | {fp(L['excess_V_ord_latin'], 3)} | "
                   f"{'`%.4f`' % hp if hp is not None else '— (not a beating config)'} | {fp(L['slot3_minus_slot1'], 3)} | {fp(L['slot2_minus_slot1'], 3)} | "
                   f"{num(L['slot_share_of_within_item_ss'], 3)} | {f(L['V_verb_crit'], 3)} | {fp(L['excess_V_verb_crit'], 3)} | {fp(L['shift_verb_minus_r1'], 3)} |")
    out.append("")
    out.append("### Table 4. Panel-level exact Clopper-Pearson 95% intervals (among primary-complete `CONST_train` beaters)\n")
    out.append("| Criterion | `k / m_beat` | Point | Two-sided CP 95% | One-sided 95% lower (descriptive) | Verdict |")
    out.append("|---|---|---|---|---|---|")
    for lab, key, v in (("A (`>= 1` core axiom)", "cp_A", P["H15-binomial-panel"]), ("B (`ATI_9_min <= 0.75`)", "cp_B", P["H15-ati9"]), ("A or B (descriptive only)", "cp_A_or_B", "descriptive")):
        cp = P[key]
        if cp["p_hat"] is None:
            out.append(f"| {lab} | `{cp['k']}/{cp['n']}` | — | — | — | {v} |")
        else:
            out.append(f"| {lab} | `{cp['k']}/{cp['n']}` | `{cp['p_hat']:.3f}` | `[{cp['ci_lo_cp95']:.3f}, {cp['ci_hi_cp95']:.3f}]` | `{cp['one_sided_lo95']:.3f}` | {v} |")
    out.append("")
    (RESULTS / "tables.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
