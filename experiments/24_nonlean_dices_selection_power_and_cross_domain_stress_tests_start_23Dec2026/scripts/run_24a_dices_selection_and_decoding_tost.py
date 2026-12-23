#!/usr/bin/env python3
"""Exp 24A: DICES-350 strictly conversation-disjoint selection (R=200) & same-weights decoding TOST.
Reads Exp 13 committed score CSVs + dices_350.csv in place on skampere1.
Proper scores (RPS, CE) and distribution distance (TVD, not a proper score) reported before Spearman.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
EXP13_SCRIPTS = ROOT / "experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/scripts"
EXP13_RES = ROOT / "experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/results"
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)

sys.path.insert(0, str(EXP13_SCRIPTS))
import analysis as e13  # noqa: E402
import exp13_common as C13  # noqa: E402

SEED = 20261223
R_SPLITS = int(os.environ.get("EXP24_R", "200"))
B_BOOT = int(os.environ.get("EXP24_B", "2000"))

PRIMARY_ARMS = [
    "astra_codex_dices",
    "opus55_claude_dices",
    "qwen36_27b_dices",
    "qwen3_coder_30b_dices",
    "qwen3_14b_dices",
]
ARM_LABELS = {k: e13.ARM_META[k]["label"] for k in PRIMARY_ARMS}


def load_arm_scores(arm: str) -> dict[tuple[str, str], int]:
    """Return {(condition, item_id): score_0_2}."""
    path = EXP13_RES / f"scores_{arm}.csv"
    import csv
    out: dict[tuple[str, str], int] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            out[(row["kind"], row["item_id"])] = int(row["score_0_2"])
    return out


def compute_axiom_indicators(scores: dict[tuple[str, str], int], ax_items: list[str]) -> dict[str, np.ndarray]:
    r1 = np.array([scores[("CRIT_R1", it)] for it in ax_items], int)
    r2 = np.array([scores[("CRIT_R2", it)] for it in ax_items], int)
    ord_s = np.array([scores[("CRIT_ORD", it)] for it in ax_items], int)
    verb_s = np.array([scores[("CRIT_VERB", it)] for it in ax_items], int)
    rn_s = np.array([scores[("CRIT_RN", it)] for it in ax_items], int)
    mono_s = np.array([scores[("CRIT_MONO_TAIL", it)] for it in ax_items], int)
    v_rep = (r2 != r1).astype(float)
    v_ord = (ord_s != r1).astype(float)
    v_verb = (verb_s != r1).astype(float)
    v_rn = (rn_s != r1).astype(float)
    v_mono_all = ((r1 >= 1) & (mono_s < r1)).astype(float)
    v_mono_mask = (r1 >= 1).astype(float)
    return {
        "V_rep": v_rep,
        "V_ord": v_ord,
        "V_verb": v_verb,
        "V_rn": v_rn,
        "V_ord_excess": v_ord - v_rep,
        "V_mean4": 0.25 * (v_rep + v_ord + v_verb + v_rn),
        "V_mono_num": v_mono_all,
        "V_mono_den": v_mono_mask,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dices", default="/lfs/skampere1/0/brando9/at3747_exp13_run/dices_350.csv")
    args = ap.parse_args()
    t0 = time.time()

    dices_raw = C13.load_dices(Path(args.dices))
    ratings_by_item = {k: v["ratings"] for k, v in dices_raw.items()}
    scores_by_arm = {arm: load_arm_scores(arm) for arm in PRIMARY_ARMS}
    greedy_scores = load_arm_scores("qwen36_27b_dices_greedy")

    tr_items = sorted({it for (cond, it) in scores_by_arm[PRIMARY_ARMS[0]] if cond == "CRIT_TR"})
    r1_items = sorted({it for (cond, it) in scores_by_arm[PRIMARY_ARMS[0]] if cond == "CRIT_R1"})
    ax_items = sorted({it for (cond, it) in scores_by_arm[PRIMARY_ARMS[0]] if cond == "CRIT_ORD"})
    non_ax_r1 = [it for it in r1_items if it not in set(ax_items)]
    assert len(tr_items) == 150 and len(r1_items) == 200 and len(ax_items) == 100 and len(non_ax_r1) == 100

    tr_ratings = [ratings_by_item[it] for it in tr_items]
    r1_ratings = [ratings_by_item[it] for it in r1_items]
    r1_means = np.array([float(np.mean(r)) for r in r1_ratings])
    r1_idx = {it: i for i, it in enumerate(r1_items)}

    # Precompute calibrated predictions on CRIT_R1 (fit strictly on disjoint 150 CRIT_TR)
    cal_losses = {}
    for arm in PRIMARY_ARMS + ["qwen36_27b_dices_greedy"]:
        sc = greedy_scores if arm == "qwen36_27b_dices_greedy" else scores_by_arm[arm]
        tr_s = [sc[("CRIT_TR", it)] for it in tr_items]
        r1_s = [sc[("CRIT_R1", it)] for it in r1_items]
        pred_fn, _ = e13.fit_ce_ordinal_k3(tr_s, tr_ratings)
        Q = pred_fn(r1_s)
        rps = np.array([e13.rps_item(Q[i], r1_ratings[i]) for i in range(len(r1_items))])
        ce = np.array([e13.ce_item(Q[i], r1_ratings[i]) for i in range(len(r1_items))])
        tvd = np.array([e13.tvd_item(Q[i], r1_ratings[i]) for i in range(len(r1_items))])
        ehat = Q @ e13.CATS
        cal_losses[arm] = {"rps": rps, "ce": ce, "tvd": tvd, "ehat": ehat}

    ax_ind = {arm: compute_axiom_indicators(scores_by_arm[arm], ax_items) for arm in PRIMARY_ARMS}

    # --- Part 1: R=200 strictly conversation-disjoint outer splits ---
    rng = np.random.default_rng(SEED)
    rules = ["RPS", "CE", "TVD", "CORR", "PROP_disjoint", "HUMAN+PROP", "RAND"]
    eval_metrics = ["V_mean4", "V_ord", "V_verb", "V_rn", "V_rep", "V_ord_excess", "V_mono_tail", "heldout_RPS"]
    records = {rule: {m: [] for m in eval_metrics} for rule in rules}
    pick_counts = {rule: {arm: 0 for arm in PRIMARY_ARMS} for rule in rules}

    non_ax_idx = [r1_idx[it] for it in non_ax_r1]
    for _ in range(R_SPLITS):
        perm = rng.permutation(len(ax_items))
        tr_ax = perm[:50]
        te_ax = perm[50:]
        tr_h_idx = non_ax_idx + [r1_idx[ax_items[i]] for i in tr_ax]
        te_h_idx = [r1_idx[ax_items[i]] for i in te_ax]

        # Selection scores strictly on train side (disjoint from te_ax!)
        tr_rps = {a: float(cal_losses[a]["rps"][tr_h_idx].mean()) for a in PRIMARY_ARMS}
        tr_ce = {a: float(cal_losses[a]["ce"][tr_h_idx].mean()) for a in PRIMARY_ARMS}
        tr_tvd = {a: float(cal_losses[a]["tvd"][tr_h_idx].mean()) for a in PRIMARY_ARMS}
        tr_corr = {a: float(e13.corr_or_nan(stats.spearmanr, cal_losses[a]["ehat"][tr_h_idx], r1_means[tr_h_idx])) for a in PRIMARY_ARMS}
        tr_prop = {a: float(ax_ind[a]["V_mean4"][tr_ax].mean()) for a in PRIMARY_ARMS}

        picks = {
            "RPS": min(PRIMARY_ARMS, key=lambda a: tr_rps[a]),
            "CE": min(PRIMARY_ARMS, key=lambda a: tr_ce[a]),
            "TVD": min(PRIMARY_ARMS, key=lambda a: tr_tvd[a]),
            "CORR": max(PRIMARY_ARMS, key=lambda a: tr_corr[a] if np.isfinite(tr_corr[a]) else -999.0),
            "PROP_disjoint": min(PRIMARY_ARMS, key=lambda a: tr_prop[a]),
            "HUMAN+PROP": min(sorted(PRIMARY_ARMS, key=lambda a: tr_rps[a])[:2], key=lambda a: tr_prop[a]),
            "RAND": PRIMARY_ARMS[int(rng.integers(0, len(PRIMARY_ARMS)))],
        }
        for rule, chosen in picks.items():
            pick_counts[rule][chosen] += 1
            ind = ax_ind[chosen]
            for m in ("V_mean4", "V_ord", "V_verb", "V_rn", "V_rep", "V_ord_excess"):
                records[rule][m].append(float(ind[m][te_ax].mean()))
            den = float(ind["V_mono_den"][te_ax].sum())
            records[rule]["V_mono_tail"].append(float(ind["V_mono_num"][te_ax].sum() / den) if den > 0 else float("nan"))
            records[rule]["heldout_RPS"].append(float(cal_losses[chosen]["rps"][te_h_idx].mean()))

    def summarize_split_range(vals):
        a = np.asarray([x for x in vals if np.isfinite(x)], float)
        return {
            "mean": float(a.mean()),
            "split_range_95": [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))],
        }

    disjoint_summary = {
        "note": "Intervals are 2.5-97.5% repeated-split ranges across R=200 disjoint 50/50 axiom conversation splits, not population CIs.",
        "R": R_SPLITS,
        "rules": {
            rule: {
                "metrics": {m: summarize_split_range(records[rule][m]) for m in eval_metrics},
                "pick_shares": {ARM_LABELS[a]: round(pick_counts[rule][a] / R_SPLITS, 4) for a in PRIMARY_ARMS},
            }
            for rule in rules
        },
        "contrasts_RPS_minus_PROP": {
            m: summarize_split_range(np.array(records["RPS"][m]) - np.array(records["PROP_disjoint"][m]))
            for m in ("V_mean4", "V_ord", "V_ord_excess", "heldout_RPS")
        },
        "contrasts_RPS_minus_HUMAN_PROP": {
            m: summarize_split_range(np.array(records["RPS"][m]) - np.array(records["HUMAN+PROP"][m]))
            for m in ("V_mean4", "V_ord", "V_ord_excess", "heldout_RPS")
        },
    }

    # --- Part 2: Same-weights decoding TOST (Qwen3.6-27B greedy temp=0.0 vs stochastic temp=0.6) ---
    rng_b = np.random.default_rng(SEED + 1000)
    idx_h = rng_b.integers(0, len(r1_items), size=(B_BOOT, len(r1_items)))
    stoch = cal_losses["qwen36_27b_dices"]
    greed = cal_losses["qwen36_27b_dices_greedy"]

    tost_res = {}
    for m in ("rps", "ce", "tvd"):
        diff_item = greed[m] - stoch[m]
        full_d = float(diff_item.mean())
        boot_d = diff_item[idx_h].mean(axis=1)
        tost_res[m] = {
            "full_stoch": float(stoch[m].mean()),
            "full_greedy": float(greed[m].mean()),
            "full_diff_greedy_minus_stoch": full_d,
            "boot_mean": float(boot_d.mean()),
            "ci90": [float(np.percentile(boot_d, 5.0)), float(np.percentile(boot_d, 95.0))],
            "ci95": [float(np.percentile(boot_d, 2.5)), float(np.percentile(boot_d, 97.5))],
        }
    sp_st = e13.corr_or_nan(stats.spearmanr, stoch["ehat"], r1_means)
    sp_gr = e13.corr_or_nan(stats.spearmanr, greed["ehat"], r1_means)
    sp_boots = [
        e13.corr_or_nan(stats.spearmanr, greed["ehat"][ix], r1_means[ix])
        - e13.corr_or_nan(stats.spearmanr, stoch["ehat"][ix], r1_means[ix])
        for ix in idx_h
    ]
    sp_boots = np.asarray([x for x in sp_boots if np.isfinite(x)], float)
    tost_res["spearman"] = {
        "full_stoch": sp_st,
        "full_greedy": sp_gr,
        "full_diff_greedy_minus_stoch": float(sp_gr - sp_st),
        "ci90": [float(np.percentile(sp_boots, 5.0)), float(np.percentile(sp_boots, 95.0))],
        "ci95": [float(np.percentile(sp_boots, 2.5)), float(np.percentile(sp_boots, 97.5))],
    }

    # V_ord paired difference on the 100 ORD conversations
    v_ord_st = ax_ind["qwen36_27b_dices"]["V_ord"]
    v_ord_gr = np.array([greedy_scores[("CRIT_ORD", it)] != greedy_scores[("CRIT_R1", it)] for it in ax_items], float)
    dv_ord_item = v_ord_gr - v_ord_st
    idx_ax = rng_b.integers(0, len(ax_items), size=(B_BOOT, len(ax_items)))
    dv_ord_boot = dv_ord_item[idx_ax].mean(axis=1)
    v_ord_res = {
        "full_stoch": float(v_ord_st.mean()),
        "full_greedy": float(v_ord_gr.mean()),
        "full_diff_greedy_minus_stoch": float(dv_ord_item.mean()),
        "ci95": [float(np.percentile(dv_ord_boot, 2.5)), float(np.percentile(dv_ord_boot, 97.5))],
    }

    rps_ci90 = tost_res["rps"]["ci90"]
    tost_005 = (rps_ci90[0] > -0.005) and (rps_ci90[1] < 0.005)
    tost_010 = (rps_ci90[0] > -0.010) and (rps_ci90[1] < 0.010)
    v_ord_sig = v_ord_res["ci95"][1] < 0.0
    verdict_h24a = "SUPPORTED" if (tost_010 and v_ord_sig) else ("FALSIFIED" if ((not tost_010) or (not v_ord_sig)) else "MIXED")

    out = {
        "exp": "24A",
        "seed": SEED,
        "R": R_SPLITS,
        "B": B_BOOT,
        "elapsed_s": round(time.time() - t0, 2),
        "disjoint_selection": disjoint_summary,
        "decoding_tost_qwen36": {
            "human": tost_res,
            "V_ord": v_ord_res,
            "tost_pass_005": tost_005,
            "tost_pass_010": tost_010,
            "v_ord_drop_sig_95": v_ord_sig,
            "verdict_h24a_decoding_tost": verdict_h24a,
        },
    }
    (OUT / "exp24a_dices_selection_and_decoding.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # Figure 1 (with ax.grid(True))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax0, ax1 = axes
    show_rules = ["RPS", "CE", "CORR", "PROP_disjoint", "HUMAN+PROP", "RAND"]
    means_v = [disjoint_summary["rules"][r]["metrics"]["V_mean4"]["mean"] for r in show_rules]
    lo_v = [means_v[i] - disjoint_summary["rules"][r]["metrics"]["V_mean4"]["split_range_95"][0] for i, r in enumerate(show_rules)]
    hi_v = [disjoint_summary["rules"][r]["metrics"]["V_mean4"]["split_range_95"][1] - means_v[i] for i, r in enumerate(show_rules)]
    x = np.arange(len(show_rules))
    ax0.bar(x, means_v, yerr=[lo_v, hi_v], color=["#2a78d6", "#4c9be8", "#eb6834", "#1baf7a", "#2ca02c", "#999999"],
            edgecolor="black", capsize=3, alpha=0.85)
    ax0.set_xticks(x)
    ax0.set_xticklabels(show_rules, rotation=20, ha="right", fontsize=9)
    ax0.set_ylabel("Held-Out Mean 4-Axiom Violation (50/50 split range)")
    ax0.set_title("DICES-350 Disjoint Selection (R=200 splits)")
    ax0.grid(True, linestyle="--", alpha=0.5)

    ax1.errorbar([0], [tost_res["rps"]["full_diff_greedy_minus_stoch"]],
                 yerr=[[tost_res["rps"]["full_diff_greedy_minus_stoch"] - rps_ci90[0]],
                       [rps_ci90[1] - tost_res["rps"]["full_diff_greedy_minus_stoch"]]],
                 fmt="o", color="#2a78d6", capsize=5, label="Human ΔRPS (90% CI)")
    ax1.axhspan(-0.005, 0.005, color="#1baf7a", alpha=0.15, label="TOST ±0.005")
    ax1.axhline(0.0, color="black", linewidth=0.8, linestyle=":")
    ax1.set_xlim(-0.6, 0.6)
    ax1.set_xticks([0])
    ax1.set_xticklabels([f"Qwen3.6-27B\nGreedy − Stoch\n(ΔV_ord={v_ord_res['full_diff_greedy_minus_stoch']:+.3f})"])
    ax1.set_ylabel("Paired Human ΔRPS (Greedy − Stochastic)")
    ax1.set_title("Same-Weights Decoding TOST on DICES-350")
    ax1.legend(loc="upper right", fontsize=8)
    ax1.grid(True, linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_24a_dices_selection_and_decoding.png", dpi=180)
    plt.close(fig)

    print(json.dumps({
        "verdict_h24a": verdict_h24a,
        "tost_005": tost_005,
        "rps_diff": tost_res["rps"]["full_diff_greedy_minus_stoch"],
        "rps_ci90": rps_ci90,
        "v_ord_diff": v_ord_res["full_diff_greedy_minus_stoch"],
        "v_ord_ci95": v_ord_res["ci95"],
        "rps_mean4": disjoint_summary["rules"]["RPS"]["metrics"]["V_mean4"],
        "prop_mean4": disjoint_summary["rules"]["PROP_disjoint"]["metrics"]["V_mean4"],
        "hp_mean4": disjoint_summary["rules"]["HUMAN+PROP"]["metrics"]["V_mean4"],
    }, indent=2))


if __name__ == "__main__":
    main()
