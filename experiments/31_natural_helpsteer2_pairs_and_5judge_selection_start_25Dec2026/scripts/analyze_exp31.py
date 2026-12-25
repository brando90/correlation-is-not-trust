#!/usr/bin/env python3
"""Exp 31 analysis: Part 31A (Zero-Synthetic-Mutation Natural HelpSteer2 validation pairs, n=87)
+ Part 31B (Multi-Judge HelpSteer2 panel & R=200 prompt-disjoint selection if open-weight CSVs present).

Reports proper scoring rules (RPS, CE) and distribution distance (TVD, NOT proper) before Spearman,
natural monotonicity violations (V_nat_ge, V_nat_gt), order flips (V_ord), forced-choice pairwise
loss & PT-PW difference, and cross-family agreement with 95% bootstrap & Clopper-Pearson CIs.
"""
from __future__ import annotations

import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import beta as beta_dist, spearmanr

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
sys.path.insert(0, str(ROOT / "experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/scripts"))
import analyze_exp27 as A27  # noqa: E402

OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)
FIG_DIR = EXP / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
EXP27_RES = ROOT / "experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/results"

SEED = 20261231
B = 2000


def cp_ci95(k: int, n: int) -> list[float]:
    if n == 0:
        return [float("nan"), float("nan")]
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def boot_mean(arr: np.ndarray, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(B, len(arr)))
    draws = arr[idx].mean(axis=1)
    return {
        "point": float(arr.mean()),
        "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "n": int(len(arr)),
    }


def analyze_31a_judge(pt_csv: Path, pw_csv: Path, e27_csv: Path | None, seed: int) -> dict:
    # Load pointwise NAT_R1 & NAT_ORD
    r1 = defaultdict(dict)
    ord_ = defaultdict(dict)
    y_map = {}
    with pt_csv.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pid, side = r["pair_id"], r["side"]
            sc, hc = int(r["score_0_4"]), int(r["human_correctness"])
            y_map[(pid, side)] = hc
            if r["probe_kind"] == "NAT_R1":
                r1[pid][side] = sc
            elif r["probe_kind"] == "NAT_ORD":
                ord_[pid][side] = sc

    # Load pairwise
    pw = defaultdict(dict)
    with pw_csv.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pw[r["pair_id"]][r["order"]] = {"choice": r["choice"], "picked_good": int(r["picked_good"])}

    pids = [p for p in sorted(r1) if "good" in r1[p] and "bad" in r1[p]]
    ge = np.array([1.0 if r1[p]["bad"] >= r1[p]["good"] else 0.0 for p in pids])
    gt = np.array([1.0 if r1[p]["bad"] > r1[p]["good"] else 0.0 for p in pids])
    tie = np.array([1.0 if r1[p]["bad"] == r1[p]["good"] else 0.0 for p in pids])
    pt_loss = np.array([1.0 if r1[p]["bad"] > r1[p]["good"] else (0.5 if r1[p]["bad"] == r1[p]["good"] else 0.0) for p in pids])
    drops = np.array([float(r1[p]["good"] - r1[p]["bad"]) for p in pids])

    # Order flips on the 174 individual responses (clustered by prompt pair_id)
    ord_pair_flip = []
    ord_item_flips = []
    for p in pids:
        if "good" in ord_[p] and "bad" in ord_[p]:
            fg = 1.0 if ord_[p]["good"] != r1[p]["good"] else 0.0
            fb = 1.0 if ord_[p]["bad"] != r1[p]["bad"] else 0.0
            ord_pair_flip.append(0.5 * (fg + fb))
            ord_item_flips.extend([fg, fb])

    # Pairwise metrics on matching pairs
    pw_pids = [p for p in pids if "good_first" in pw[p] and "bad_first" in pw[p]]
    pw_ci, pw_fl, pw_rt, pf, diff = [], [], [], [], []
    for p in pw_pids:
        g1, g2 = pw[p]["good_first"]["picked_good"], pw[p]["bad_first"]["picked_good"]
        c_inv = 1.0 if (g1 == 0 and g2 == 0) else 0.0
        fl = 1.0 if (g1 != g2) else 0.0
        rt = 1.0 - 0.5 * (g1 + g2)
        p_a = 0.5 * ((1.0 if pw[p]["good_first"]["choice"] == "A" else 0.0) + (1.0 if pw[p]["bad_first"]["choice"] == "A" else 0.0))
        pt_l = 1.0 if r1[p]["bad"] > r1[p]["good"] else (0.5 if r1[p]["bad"] == r1[p]["good"] else 0.0)
        pw_ci.append(c_inv)
        pw_fl.append(fl)
        pw_rt.append(rt)
        pf.append(p_a)
        diff.append(pt_l - rt)

    pw_ci_a, pw_fl_a, pw_rt_a, diff_a = map(np.array, (pw_ci, pw_fl, pw_rt, diff))

    # Calibrated human proper scores on all 174 validation responses using Exp 27 train-only calibrator
    human_block = None
    if e27_csv and e27_csv.is_file():
        tr_s, tr_y = [], []
        with e27_csv.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["split"] == "train":
                    tr_s.append(float(r["score_0_4"]))
                    tr_y.append(int(r["human_correctness"]))
        s_tr, y_tr = np.array(tr_s), np.array(tr_y)
        a_hat, cuts_hat = A27.fit_ce_ordinal(s_tr, y_tr)
        # Cluster by pair_id (average of good & bad response losses per prompt)
        s_all, y_all = [], []
        for p in pids:
            for side in ("good", "bad"):
                s_all.append(float(r1[p][side]))
                y_all.append(int(y_map[(p, side)]))
        s_all_a, y_all_a = np.array(s_all), np.array(y_all)
        p_cal = A27.ordinal_probs(s_all_a, a_hat, cuts_hat)
        counts = np.bincount(y_tr, minlength=A27.K).astype(float) + 0.5
        p_const = np.tile(counts / counts.sum(), (len(y_all_a), 1))
        # Reshape (n_pairs, 2) -> prompt-clustered mean
        rps_p = A27.item_rps(p_cal, y_all_a).reshape(-1, 2).mean(axis=1)
        rps_c = A27.item_rps(p_const, y_all_a).reshape(-1, 2).mean(axis=1)
        ce_p = A27.item_ce(p_cal, y_all_a).reshape(-1, 2).mean(axis=1)
        ce_c = A27.item_ce(p_const, y_all_a).reshape(-1, 2).mean(axis=1)
        tvd_p = A27.item_tvd(p_cal, y_all_a).reshape(-1, 2).mean(axis=1)
        tvd_c = A27.item_tvd(p_const, y_all_a).reshape(-1, 2).mean(axis=1)
        human_block = {
            "n_responses": len(y_all_a),
            "n_prompts": len(pids),
            "RPS": boot_mean(rps_p, seed + 1),
            "RPS_CONST_train": float(rps_c.mean()),
            "delta_RPS_vs_CONST_train": boot_mean(rps_p - rps_c, seed + 2),
            "CE": boot_mean(ce_p, seed + 3),
            "CE_CONST_train": float(ce_c.mean()),
            "delta_CE_vs_CONST_train": boot_mean(ce_p - ce_c, seed + 5),
            "TVD_not_proper": boot_mean(tvd_p, seed + 4),
            "TVD_CONST_train": float(tvd_c.mean()),
            "delta_TVD_vs_CONST_train": boot_mean(tvd_p - tvd_c, seed + 6),
            "Spearman": float(spearmanr(s_all_a, y_all_a).statistic),
        }

    k_ge, k_gt, k_tie = int(ge.sum()), int(gt.sum()), int(tie.sum())
    k_ci, k_fl = int(pw_ci_a.sum()), int(pw_fl_a.sum())
    return {
        "n_pairs": len(pids),
        "human_proper_scores": human_block,
        "pointwise": {
            "k_ge": k_ge, "V_nat_ge": boot_mean(ge, seed + 10), "cp95_ge": cp_ci95(k_ge, len(pids)),
            "k_gt": k_gt, "V_nat_gt": boot_mean(gt, seed + 11), "cp95_gt": cp_ci95(k_gt, len(pids)),
            "k_tie": k_tie, "tie_rate": k_tie / len(pids),
            "mean_drop": boot_mean(drops, seed + 12),
            "pt_loss": boot_mean(pt_loss, seed + 13),
            "V_ord": boot_mean(np.array(ord_pair_flip), seed + 14) if ord_pair_flip else None,
            "k_ord_item_flips": int(sum(ord_item_flips)),
            "n_ord_items": len(ord_item_flips),
        },
        "pairwise": {
            "n_pairs": len(pw_pids),
            "k_strict_inv": k_ci, "strict_inv": boot_mean(pw_ci_a, seed + 20), "cp95_strict_inv": cp_ci95(k_ci, len(pw_pids)),
            "k_flip": k_fl, "flip": boot_mean(pw_fl_a, seed + 21),
            "rt_loss": boot_mean(pw_rt_a, seed + 22),
            "acc": 1.0 - float(pw_rt_a.mean()),
            "abstain_coverage": 1.0 - float(pw_fl_a.mean()),
            "cond_err_covered": float(k_ci / max(len(pw_pids) - k_fl, 1)),
            "p_pick_first": float(np.mean(pf)),
            "pt_minus_pw": boot_mean(diff_a, seed + 23),
        },
    }


def make_figure(judges: dict) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.5))
    jnames = list(judges.keys())
    x = np.arange(len(jnames))
    short = [j.split(" (")[0] for j in jnames]

    # Panel A: Natural Monotonicity Violations (Zero Synthetic Edits)
    ax = axes[0]
    w = 0.26
    v_ge = [judges[j]["pointwise"]["V_nat_ge"]["point"] for j in jnames]
    v_gt = [judges[j]["pointwise"]["V_nat_gt"]["point"] for j in jnames]
    v_ord = [judges[j]["pointwise"]["V_ord"]["point"] if judges[j]["pointwise"]["V_ord"] else 0.0 for j in jnames]
    ax.bar(x - w, v_ge, w, label=r"$V_{\mathrm{nat}}$ ($\geq$, tie-incl.)", color="#c0392b")
    ax.bar(x, v_gt, w, label=r"$V_{\mathrm{nat}}$ ($>$, strict inv.)", color="#e67e22")
    ax.bar(x + w, v_ord, w, label=r"$V_{\mathrm{ord}}$ (batch order flip)", color="#2980b9")
    ax.axhline(0.10, ls="--", color="black", lw=1.0, label="0.10 threshold")
    ax.set_xticks(x)
    ax.set_xticklabels(short, fontsize=9.5)
    ax.set_ylabel("Violation / flip rate (lower is better)", fontsize=9.5)
    ax.set_title("A. Natural HelpSteer2 Pairs (Zero Edits; n=82 Opus, n=87 Astra)", fontsize=10.2, fontweight="bold")
    ax.set_ylim(0, 0.72)
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8)

    # Panel B: Pointwise vs Ceiling-Free Pairwise on Exact Same Natural Pairs
    ax2 = axes[1]
    pt = [judges[j]["pointwise"]["pt_loss"]["point"] for j in jnames]
    pw = [judges[j]["pairwise"]["rt_loss"]["point"] for j in jnames]
    ci = [judges[j]["pairwise"]["strict_inv"]["point"] for j in jnames]
    ax2.bar(x - w, pt, w, label="Pointwise 0-4 loss", color="#95a5a6")
    ax2.bar(x, pw, w, label="Pairwise 2-order RT loss", color="#27ae60")
    ax2.bar(x + w, ci, w, label="Pairwise strict inversion", color="#8e44ad")
    ax2.set_xticks(x)
    ax2.set_xticklabels(short, fontsize=9.5)
    ax2.set_ylabel("Decision loss / inversion rate", fontsize=9.5)
    ax2.set_title("B. Natural Pairs: Pointwise vs. Ceiling-Free Pairwise", fontsize=10.5, fontweight="bold")
    ax2.set_ylim(0, 0.45)
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=8)

    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp31_natural_pairs.pdf"
    out_png = OUT / "fig_exp31_natural_pairs.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    judges = {}
    configs = [
        ("opus55_claude", "claude-opus-5-5 (Claude Code CLI)", EXP27_RES / "scores_opus55_claude_exp27.csv"),
        ("astra_codex", "gpt-6-astra (Codex CLI)", EXP27_RES / "scores_astra_codex_exp27.csv"),
    ]
    for idx, (cfg, label, e27) in enumerate(configs):
        p_pt = OUT / f"scores_{cfg}_exp31a_pt.csv"
        p_pw = OUT / f"choices_{cfg}_exp31a_pw.csv"
        if p_pt.is_file() and p_pw.is_file() and sum(1 for _ in p_pt.open()) > 1 and sum(1 for _ in p_pw.open()) > 1:
            judges[label] = analyze_31a_judge(p_pt, p_pw, e27, SEED + idx * 100)

    # Cross-family pairwise agreement if both present
    cross_fam = None
    p_as_pw = OUT / "choices_astra_codex_exp31a_pw.csv"
    p_op_pw = OUT / "choices_opus55_claude_exp31a_pw.csv"
    if p_as_pw.is_file() and p_op_pw.is_file():
        def load_pw(p: Path):
            d = defaultdict(dict)
            for r in csv.DictReader(p.open(newline="", encoding="utf-8")):
                d[r["pair_id"]][r["order"]] = int(r["picked_good"])
            return d
        as_, op = load_pw(p_as_pw), load_pw(p_op_pw)
        common = [i for i in sorted(set(as_) & set(op)) if len(as_[i]) == 2 and len(op[i]) == 2]
        if common:
            both_ok = both_inv = agree = 0
            for i in common:
                a_ok = (as_[i]["good_first"] == 1 and as_[i]["bad_first"] == 1)
                a_inv = (as_[i]["good_first"] == 0 and as_[i]["bad_first"] == 0)
                o_ok = (op[i]["good_first"] == 1 and op[i]["bad_first"] == 1)
                o_inv = (op[i]["good_first"] == 0 and op[i]["bad_first"] == 0)
                if a_ok and o_ok:
                    both_ok += 1; agree += 1
                elif a_inv and o_inv:
                    both_inv += 1; agree += 1
            cross_fam = {
                "n_pairs": len(common),
                "n_agree": agree,
                "agree_coverage": agree / len(common),
                "n_both_ok": both_ok,
                "n_joint_strict_inv": both_inv,
                "agree_strict_inv_rate": both_inv / max(agree, 1),
                "cp95_joint_strict_inv": cp_ci95(both_inv, agree),
            }

    h31a_mono = "SUPPORTED" if any(
        jd["human_proper_scores"] is not None
        and jd["human_proper_scores"]["delta_RPS_vs_CONST_train"]["ci95"][1] < 0.0
        and jd["pointwise"]["V_nat_ge"]["point"] >= 0.10
        and jd["pointwise"]["V_nat_ge"]["ci95"][0] > 0.03
        for jd in judges.values()
    ) else "NOT_SUPPORTED"
    h31a_pw = "SUPPORTED" if (judges and all(
        jd["pairwise"]["pt_minus_pw"]["ci95"][0] > 0.0 for jd in judges.values()
    )) else "NOT_SUPPORTED"

    fig_path = str(make_figure(judges).relative_to(ROOT)) if judges else None
    summary = {
        "exp": "31A",
        "date": "2026-12-25",
        "protocol_deviations_disclosed": [
            "Exp 31A used a paraphrased 0-4 rubric (anchors 4->0, 4-item batches) rather than verbatim Exp 27 RUBRIC_HS2 (anchors 0->4, 5-item mixed batches), transferring Exp 27's train-only calibrator across rubrics.",
            "NAT_R1 concatenated 87 high-rated then 87 low-rated responses (43/44 single-label batches rather than mixed batches).",
            "Pairwise prompt retained Exp 30A's numbers/polarity attention hint.",
        ],
        "judges": judges,
        "cross_family_pairwise_agreement": cross_fam,
        "verdict_H31A_natural_monotone": h31a_mono,
        "verdict_H31A_natural_pw_beats_pt": h31a_pw,
        "figure": fig_path,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (OUT / "summary_exp31.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
