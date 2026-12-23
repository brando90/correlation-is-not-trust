#!/usr/bin/env python3
"""Exp 24B: DICES-350 power/MDE curve (n_ho=200) + complete Exp 20E all-3-pairs resolution on Lean.
Reads private Lean items.jsonl and public dices_350.csv in place on skampere1.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import norm, spearmanr

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
EXP13_SCRIPTS = ROOT / "experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/scripts"
EXP13_RES = ROOT / "experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/results"
EXP18_SCRIPTS = ROOT / "experiments/18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026/scripts"
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(EXP13_SCRIPTS))
sys.path.insert(0, str(EXP18_SCRIPTS))
import analysis as e13  # noqa: E402
import exp13_common as C13  # noqa: E402
import selection_uncertainty as su  # noqa: E402

SEED = 20261223
B = int(os.environ.get("EXP24_B", "2000"))
Z_ALPHA = 1.959963984540054
Z_POWER80 = Z_ALPHA + 0.8416212335729143
NS_DICES = [25, 50, 100, 200, 400]
NS_LEAN_HUMAN = [15, 30, 60, 120, 240]
NS_LEAN_PROBE = [5, 8, 10, 15, 20]


def power_from_se(effect: float, se: float) -> float:
    if se <= 0 or not np.isfinite(se):
        return float("nan")
    z = abs(effect) / se
    return float(norm.sf(Z_ALPHA - z) + norm.cdf(-Z_ALPHA - z))


def load_arm_scores(arm: str) -> dict[tuple[str, str], int]:
    out = {}
    with (EXP13_RES / f"scores_{arm}.csv").open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[(row["kind"], row["item_id"])] = int(row["score_0_2"])
    return out


def dices_power_analysis(dices_csv: str) -> dict:
    dices_raw = C13.load_dices(Path(dices_csv))
    ratings = {k: v["ratings"] for k, v in dices_raw.items()}
    sc_opus = load_arm_scores("opus55_claude_dices")
    sc_astra = load_arm_scores("astra_codex_dices")
    tr_items = sorted({it for (c, it) in sc_opus if c == "CRIT_TR"})
    r1_items = sorted({it for (c, it) in sc_opus if c == "CRIT_R1"})
    ax_items = sorted({it for (c, it) in sc_opus if c == "CRIT_ORD"})
    tr_r = [ratings[it] for it in tr_items]
    r1_r = [ratings[it] for it in r1_items]
    r1_means = np.array([float(np.mean(r)) for r in r1_r])

    def get_losses(sc):
        fn, _ = e13.fit_ce_ordinal_k3([sc[("CRIT_TR", it)] for it in tr_items], tr_r)
        Q = fn([sc[("CRIT_R1", it)] for it in r1_items])
        return {
            "rps": np.array([e13.rps_item(Q[i], r1_r[i]) for i in range(len(r1_items))]),
            "ce": np.array([e13.ce_item(Q[i], r1_r[i]) for i in range(len(r1_items))]),
            "tvd": np.array([e13.tvd_item(Q[i], r1_r[i]) for i in range(len(r1_items))]),
            "ehat": Q @ e13.CATS,
        }

    L_op = get_losses(sc_opus)
    L_as = get_losses(sc_astra)
    full_eff = {
        "rps": float(L_as["rps"].mean() - L_op["rps"].mean()),
        "ce": float(L_as["ce"].mean() - L_op["ce"].mean()),
        "tvd": float(L_as["tvd"].mean() - L_op["tvd"].mean()),
        "spearman": float(e13.corr_or_nan(spearmanr, L_as["ehat"], r1_means) - e13.corr_or_nan(spearmanr, L_op["ehat"], r1_means)),
    }

    human_curve = {}
    for n in NS_DICES:
        rng = np.random.default_rng(SEED + n * 100)
        idx = rng.integers(0, len(r1_items), size=(B, n))
        row = {}
        for m in ("rps", "ce", "tvd"):
            d = (L_as[m] - L_op[m])[idx].mean(axis=1)
            se = float(d.std(ddof=1))
            row[m] = {"se": se, "mde_80": float(Z_POWER80 * se), "power_at_full_eff": power_from_se(full_eff[m], se)}
        sp_d = np.array([
            e13.corr_or_nan(spearmanr, L_as["ehat"][ix], r1_means[ix])
            - e13.corr_or_nan(spearmanr, L_op["ehat"][ix], r1_means[ix])
            for ix in idx
        ], float)
        sp_d = sp_d[np.isfinite(sp_d)]
        se_sp = float(sp_d.std(ddof=1))
        row["spearman"] = {"se": se_sp, "mde_80": float(Z_POWER80 * se_sp), "power_at_full_eff": power_from_se(full_eff["spearman"], se_sp)}
        human_curve[str(n)] = row

    se200 = human_curve["200"]["rps"]["se"]
    n_needed_rps = float(200.0 * (Z_POWER80 * se200 / max(abs(full_eff["rps"]), 1e-9)) ** 2)

    # Axiom excess (V_ord - V_rep) difference between gpt-6-astra (+0.100) and claude-opus-5-5 (0.000)
    exc_as = np.array([(sc_astra[("CRIT_ORD", it)] != sc_astra[("CRIT_R1", it)]) - (sc_astra[("CRIT_R2", it)] != sc_astra[("CRIT_R1", it)]) for it in ax_items], float)
    exc_op = np.array([(sc_opus[("CRIT_ORD", it)] != sc_opus[("CRIT_R1", it)]) - (sc_opus[("CRIT_R2", it)] != sc_opus[("CRIT_R1", it)]) for it in ax_items], float)
    d_exc = exc_as - exc_op
    full_exc = float(d_exc.mean())
    ax_curve = {}
    for n in [25, 50, 100, 200]:
        rng = np.random.default_rng(SEED + 5000 + n)
        idx = rng.integers(0, len(ax_items), size=(B, n))
        d = d_exc[idx].mean(axis=1)
        se = float(d.std(ddof=1))
        ax_curve[str(n)] = {"se": se, "mde_80": float(Z_POWER80 * se), "power_at_full_eff": power_from_se(full_exc, se)}
    se100_ax = ax_curve["100"]["se"]
    n_needed_ax = float(100.0 * (Z_POWER80 * se100_ax / max(abs(full_exc), 1e-9)) ** 2)

    return {
        "pair": ["opus55_claude_dices", "astra_codex_dices"],
        "full_human_effect_astra_minus_opus": full_eff,
        "n_needed_80pct_human_rps": n_needed_rps,
        "human_curve": human_curve,
        "full_axiom_excess_diff": full_exc,
        "n_needed_80pct_axiom_excess": n_needed_ax,
        "axiom_curve": ax_curve,
    }


def lean_exp20e_all_pairs() -> dict:
    items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec = su.setup()
    full_mtr = {t: 1 for t in tr_tasks}
    full_mho = {t: 1 for t in ho_tasks}
    pairs = [
        ("prereg_top2", "e10_opus55_claude", "e14_opus55_claude_h1single"),
        ("exp10_distinct_models", "e10_opus55_claude", "e10_astra_codex"),
        ("executed_top2", "e10_opus55_claude", "e14_astra_codex_h1single"),
    ]
    P = dec["POOLED_H1"]
    pnames = P["names"]
    X_wk = P["L"]["D1_weak_xfer"]

    out = {}
    for idx_pair, (label, c1, c2) in enumerate(pairs):
        s1 = su.stats_for(human[c1], full_mtr, full_mho)
        s2 = su.stats_for(human[c2], full_mtr, full_mho)
        full_eff = {m: float(s2[m] - s1[m]) for m in ("rps", "ce", "tvd", "spearman")}

        h1, h2 = human[c1], human[c2]
        fit1 = su.e07.fit_ce_ordinal(h1["tr_s"], h1["tr_R"])
        fit2 = su.e07.fit_ce_ordinal(h2["tr_s"], h2["tr_R"])
        L1 = su.e07.per_item_losses(fit1(h1["ho_s"]), h1["ho_R"])
        L2 = su.e07.per_item_losses(fit2(h2["ho_s"]), h2["ho_R"])
        by_t1 = {t: [i for i, x in enumerate(h1["ho_task"]) if x == t] for t in ho_tasks}
        by_t2 = {t: [i for i, x in enumerate(h2["ho_task"]) if x == t] for t in ho_tasks}
        ho_m1 = np.array([float(np.mean(r)) for r in h1["ho_R"]])
        ho_m2 = np.array([float(np.mean(r)) for r in h2["ho_R"]])
        s1_raw, s2_raw = h1["ho_s"] * 5.0, h2["ho_s"] * 5.0

        curve = {}
        for n_ho in NS_LEAN_HUMAN:
            rng = np.random.default_rng(SEED + n_ho * 1000 + idx_pair * 37)
            diffs = np.zeros((B, 4), float)
            for b in range(B):
                chosen = rng.integers(0, len(ho_tasks), n_ho)
                ix1 = [i for t_i in chosen for i in by_t1[ho_tasks[t_i]]]
                ix2 = [i for t_i in chosen for i in by_t2[ho_tasks[t_i]]]
                diffs[b, 0] = L2["rps"][ix2].mean() - L1["rps"][ix1].mean()
                diffs[b, 1] = L2["ce"][ix2].mean() - L1["ce"][ix1].mean()
                diffs[b, 2] = L2["tvd"][ix2].mean() - L1["tvd"][ix1].mean()
                sp1 = su.e07.spearman_corr(list(s1_raw[ix1]), list(ho_m1[ix1]))
                sp2 = su.e07.spearman_corr(list(s2_raw[ix2]), list(ho_m2[ix2]))
                diffs[b, 3] = np.nan if (sp1 is None or sp2 is None) else (sp2 - sp1)
            row = {}
            for idx_m, m in enumerate(("rps", "ce", "tvd", "spearman")):
                a = diffs[:, idx_m]; a = a[np.isfinite(a)]
                se = float(a.std(ddof=1))
                row[m] = {"se": se, "mde_80": float(Z_POWER80 * se), "power_at_full_eff": power_from_se(full_eff[m], se)}
            curve[str(n_ho)] = row

        se15 = curve["15"]["rps"]["se"]
        n_needed_rps = float(15.0 * (Z_POWER80 * se15 / max(abs(full_eff["rps"]), 1e-9)) ** 2)

        # Lean D1_weak_xfer power
        i1, i2 = pnames.index(c1), pnames.index(c2)
        ok = ~np.isnan(X_wk[i1]) & ~np.isnan(X_wk[i2])
        d_task = X_wk[i2, ok] - X_wk[i1, ok]
        lean_eff = float(d_task.mean())
        lean_curve = {}
        rng_l = np.random.default_rng(SEED + 9000 + idx_pair * 37)
        for n_l in NS_LEAN_PROBE:
            means = [float(rng_l.choice(d_task, size=n_l, replace=True).mean()) for _ in range(B)]
            se_l = float(np.std(means, ddof=1))
            lean_curve[str(n_l)] = {
                "se": se_l,
                "mde_80": float(Z_POWER80 * se_l),
                "power_normal": power_from_se(lean_eff, se_l),
            }

        out[label] = {
            "c1": c1,
            "c2": c2,
            "c1_rps": float(s1["rps"]),
            "c2_rps": float(s2["rps"]),
            "full_human_effect": full_eff,
            "n_needed_80pct_human_rps_plugin": n_needed_rps,
            "human_curve_fixed_cal": curve,
            "lean_d1_weak_eff": lean_eff,
            "lean_curve": lean_curve,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dices", default="/lfs/skampere1/0/brando9/at3747_exp13_run/dices_350.csv")
    args = ap.parse_args()
    t0 = time.time()

    dices_res = dices_power_analysis(args.dices)
    lean_res = lean_exp20e_all_pairs()
    out = {
        "exp": "24B",
        "seed": SEED,
        "B": B,
        "elapsed_s": round(time.time() - t0, 2),
        "dices_350_power": dices_res,
        "lean_exp20e_all_3_pairs": lean_res,
    }
    (OUT / "exp24b_power_dices_and_exp20e.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # Figure 2 (with ax.grid(True))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax0, ax1 = axes
    ns_d = NS_DICES
    p_rps_d = [dices_res["human_curve"][str(n)]["rps"]["power_at_full_eff"] for n in ns_d]
    ns_ax = [25, 50, 100, 200]
    p_ax_d = [dices_res["axiom_curve"][str(n)]["power_at_full_eff"] for n in ns_ax]
    ax0.plot(ns_d, p_rps_d, "o-", color="#2a78d6", label="DICES Human ΔRPS (Opus vs Astra)")
    ax0.plot(ns_ax, p_ax_d, "s--", color="#eb6834", label="DICES Axiom Δ(V_ord−V_rep)")
    ax0.axhline(0.80, color="gray", linestyle=":", label="80% Power")
    ax0.set_xlabel("Evaluation Conversations (n)")
    ax0.set_ylabel("Power (α = 0.05)")
    ax0.set_title("DICES-350 Power: Human RPS vs. Order-Flip Excess")
    ax0.set_ylim(0, 1.05)
    ax0.legend(fontsize=8)
    ax0.grid(True, linestyle="--", alpha=0.5)

    pair_labels = ["Prereg\n(e10 vs e14 Opus)", "Distinct\n(e10 Opus vs Astra)", "Executed\n(e10 Opus vs e14 Astra)"]
    pair_keys = ["prereg_top2", "exp10_distinct_models", "executed_top2"]
    n_vals = [lean_res[k]["n_needed_80pct_human_rps_plugin"] for k in pair_keys]
    ax1.bar(np.arange(3), n_vals, color=["#1baf7a", "#2a78d6", "#eb6834"], edgecolor="black", alpha=0.85)
    ax1.set_xticks(np.arange(3))
    ax1.set_xticklabels(pair_labels, fontsize=9)
    ax1.set_ylabel("Plug-In Human Tasks Needed for 80% Power")
    ax1.set_title("Exp 20E Complete All-3-Pairs Resolution (Lean)")
    ax1.grid(True, linestyle="--", alpha=0.5)
    for i, v in enumerate(n_vals):
        ax1.text(i, v * 1.02, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "fig2_24b_power_dices_and_exp20e.png", dpi=180)
    plt.close(fig)

    print(json.dumps({
        "dices_n_needed_rps": round(dices_res["n_needed_80pct_human_rps"], 1),
        "dices_power_n200_rps": round(dices_res["human_curve"]["200"]["rps"]["power_at_full_eff"], 4),
        "dices_n_needed_ax": round(dices_res["n_needed_80pct_axiom_excess"], 1),
        "dices_power_n100_ax": round(dices_res["axiom_curve"]["100"]["power_at_full_eff"], 4),
        "lean_pairs_n_needed": {k: round(lean_res[k]["n_needed_80pct_human_rps_plugin"], 1) for k in pair_keys},
        "lean_pairs_drps": {k: round(lean_res[k]["full_human_effect"]["rps"], 5) for k in pair_keys},
        "lean_pairs_dweak": {k: round(lean_res[k]["lean_d1_weak_eff"], 4) for k in pair_keys},
    }, indent=2))


if __name__ == "__main__":
    main()
