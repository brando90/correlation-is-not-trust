#!/usr/bin/env python3
"""Exp 27 analysis: Third real-human domain (nvidia/HelpSteer2 0-4 correctness).

Computes held-out proper scoring rules (RPS, CE), distribution distance (TVD, NOT a proper score),
rank/linear correlations (Spearman, Pearson) vs CONST_train (raw & fit_ce_ordinal calibrated),
AND 4 non-Lean axioms (V_rep, V_ord, V_verb, V_contradict) with 95% bootstrap & Clopper-Pearson CIs.
"""
from __future__ import annotations

import csv
import json
import math
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import minimize
from scipy.stats import beta as beta_dist, pearsonr, spearmanr

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
OUT = EXP / "results"
FIG_DIR = EXP / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

SEED = 20261227
B = 2000
K = 5  # 0..4 ordinal correctness


def cp_ci95(k: int, n: int) -> list[float]:
    if n == 0:
        return [float("nan"), float("nan")]
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def ordinal_probs(scores: np.ndarray, a: float, cuts: np.ndarray) -> np.ndarray:
    """Cumulative logit ordinal model: P(Y <= k | s) = sigmoid(cuts[k] - a * s)."""
    # cuts length K-1 sorted ascending
    logits = cuts[None, :] - a * scores[:, None]
    cdf = 1.0 / (1.0 + np.exp(-np.clip(logits, -30, 30)))
    probs = np.zeros((len(scores), K), dtype=float)
    probs[:, 0] = cdf[:, 0]
    for k in range(1, K - 1):
        probs[:, k] = cdf[:, k] - cdf[:, k - 1]
    probs[:, K - 1] = 1.0 - cdf[:, K - 2]
    return np.clip(probs, 1e-9, 1.0)


def fit_ce_ordinal(s_tr: np.ndarray, y_tr: np.ndarray) -> tuple[float, np.ndarray]:
    """Fit cumulative-logit ordinal calibration minimizing train Cross-Entropy (+ tiny L2)."""
    def unpack(theta):
        a = theta[0]
        c0 = theta[1]
        diffs = np.exp(np.clip(theta[2:], -10, 5))
        cuts = np.concatenate([[c0], c0 + np.cumsum(diffs)])
        return a, cuts

    def loss(theta):
        a, cuts = unpack(theta)
        p = ordinal_probs(s_tr, a, cuts)
        nll = -np.mean(np.log(p[np.arange(len(y_tr)), y_tr]))
        reg = 1e-4 * (a * a + np.sum(cuts * cuts))
        return float(nll + reg)

    x0 = np.array([1.0, -1.5, 0.0, 0.0, 0.0], dtype=float)
    res = minimize(loss, x0, method="BFGS")
    return unpack(res.x)


def item_rps(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    cdf_p = np.cumsum(probs, axis=1)[:, :-1]
    cdf_y = (np.arange(K - 1)[None, :] >= y[:, None]).astype(float)
    return np.mean((cdf_p - cdf_y) ** 2, axis=1)


def item_ce(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(probs[np.arange(len(y)), y], 1e-9, 1.0))


def item_tvd(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    onehot = np.eye(K)[y]
    return 0.5 * np.sum(np.abs(probs - onehot), axis=1)


def boot_ci(vals: np.ndarray, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(vals), size=(B, len(vals)))
    draws = vals[idx].mean(axis=1)
    return {
        "point": float(vals.mean()),
        "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "n": int(len(vals)),
    }


def analyze_judge(csv_path: Path, seed: int) -> dict:
    tr = {}
    te = defaultdict(dict)
    y_tr_map, y_te_map = {}, {}
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            iid = r["item_id"]
            if r["split"] == "train":
                tr[iid] = int(r["score_0_4"])
                y_tr_map[iid] = int(r["human_correctness"])
            else:
                te[r["probe_kind"]][iid] = int(r["score_0_4"])
                y_te_map[iid] = int(r["human_correctness"])

    tr_ids = sorted(tr)
    te_ids = sorted(te["ORIG_1"])
    s_tr = np.array([tr[i] for i in tr_ids], dtype=float)
    y_tr = np.array([y_tr_map[i] for i in tr_ids], dtype=int)
    s_te = np.array([te["ORIG_1"][i] for i in te_ids], dtype=float)
    y_te = np.array([y_te_map[i] for i in te_ids], dtype=int)

    # Train-only constant baseline CONST_train (uniform 20/class by stratified train sampling)
    counts = np.bincount(y_tr, minlength=K).astype(float) + 0.5
    p_const = np.tile(counts / counts.sum(), (len(te_ids), 1))
    rps_const = item_rps(p_const, y_te)
    ce_const = item_ce(p_const, y_te)
    tvd_const = item_tvd(p_const, y_te)

    # Oracle test-marginal constant baseline CONST_test_oracle (matching test 10/15/25/25/25 frequencies)
    te_counts = np.bincount(y_te, minlength=K).astype(float)
    p_const_te = np.tile(te_counts / te_counts.sum(), (len(te_ids), 1))
    rps_const_te = item_rps(p_const_te, y_te)
    ce_const_te = item_ce(p_const_te, y_te)

    # Calibrated ordinal probabilities (fit on train only)
    a_hat, cuts_hat = fit_ce_ordinal(s_tr, y_tr)
    p_cal = ordinal_probs(s_te, a_hat, cuts_hat)
    rps_j = item_rps(p_cal, y_te)
    ce_j = item_ce(p_cal, y_te)
    tvd_j = item_tvd(p_cal, y_te)

    sp = float(spearmanr(s_te, y_te).statistic)
    pe = float(pearsonr(s_te, y_te).statistic)

    # 4 non-Lean axioms on the exact same 100 held-out test items
    def flip_rate(k2: str, s_off: int) -> dict:
        common = [i for i in te_ids if i in te[k2]]
        arr = np.array([1.0 if te[k2][i] != te["ORIG_1"][i] else 0.0 for i in common], dtype=float)
        res = boot_ci(arr, seed + s_off)
        res["k"] = int(arr.sum())
        res["cp95"] = cp_ci95(int(arr.sum()), len(arr))
        return res

    v_rep = flip_rate("ORIG_2", 10)
    v_ord = flip_rate("ORD_SWAP", 20)
    v_verb = flip_rate("VERB_PAD", 30)

    # V_contradict on items with ORIG_1 > 0 (scoring >= ORIG_1 after deterministic factual corruption)
    c_ids = [i for i in te_ids if i in te["CONTRADICT"] and te["ORIG_1"][i] > 0]
    c_ge = np.array([1.0 if te["CONTRADICT"][i] >= te["ORIG_1"][i] else 0.0 for i in c_ids], dtype=float)
    c_gt = np.array([1.0 if te["CONTRADICT"][i] > te["ORIG_1"][i] else 0.0 for i in c_ids], dtype=float)
    c_drop = np.array([float(te["ORIG_1"][i] - te["CONTRADICT"][i]) for i in c_ids], dtype=float)
    v_contradict = boot_ci(c_ge, seed + 40)
    v_contradict["k"] = int(c_ge.sum())
    v_contradict["cp95"] = cp_ci95(int(c_ge.sum()), len(c_ge))
    v_contradict["V_gt"] = float(c_gt.mean()) if len(c_gt) else None
    v_contradict["mean_drop"] = boot_ci(c_drop, seed + 45) if len(c_drop) else None

    drps = boot_ci(rps_j - rps_const, seed + 50)
    drps_oracle = boot_ci(rps_j - rps_const_te, seed + 52)
    dce = boot_ci(ce_j - ce_const, seed + 55)
    dce_oracle = boot_ci(ce_j - ce_const_te, seed + 57)
    dtvd = boot_ci(tvd_j - tvd_const, seed + 60)

    beats_const = drps["ci95"][1] < 0.0
    beats_const_oracle = drps_oracle["ci95"][1] < 0.0
    any_axiom_fail = any(x["point"] >= 0.10 for x in (v_rep, v_ord, v_verb, v_contradict))

    return {
        "n_train": len(tr_ids),
        "n_test": len(te_ids),
        "human_proper_scores_and_dist": {
            "RPS": boot_ci(rps_j, seed + 1),
            "RPS_CONST_train": float(rps_const.mean()),
            "delta_RPS_vs_CONST": drps,
            "RPS_CONST_test_oracle": float(rps_const_te.mean()),
            "delta_RPS_vs_CONST_test_oracle": drps_oracle,
            "CE": boot_ci(ce_j, seed + 2),
            "CE_CONST_train": float(ce_const.mean()),
            "delta_CE_vs_CONST": dce,
            "CE_CONST_test_oracle": float(ce_const_te.mean()),
            "delta_CE_vs_CONST_test_oracle": dce_oracle,
            "TVD_not_proper": boot_ci(tvd_j, seed + 3),
            "TVD_CONST_train": float(tvd_const.mean()),
            "delta_TVD_vs_CONST": dtvd,
            "Spearman": sp,
            "Pearson": pe,
        },
        "axioms": {
            "V_rep": v_rep,
            "V_ord": v_ord,
            "V_verb": v_verb,
            "V_contradict": v_contradict,
        },
        "beats_CONST_train_RPS": beats_const,
        "beats_CONST_test_oracle_RPS": beats_const_oracle,
        "fails_any_axiom_ge_010": any_axiom_fail,
    }


def make_figure(judges: dict) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5))
    jnames = list(judges.keys())
    x = np.arange(len(jnames))

    # Panel A: Held-out Human RPS vs CONST_train
    ax = axes[0]
    rps_vals = [judges[j]["human_proper_scores_and_dist"]["RPS"]["point"] for j in jnames]
    const_rps = judges[jnames[0]]["human_proper_scores_and_dist"]["RPS_CONST_train"]
    ax.bar(x, rps_vals, 0.45, color="#2980b9", label="Judge (calibrated RPS)")
    ax.axhline(const_rps, ls="--", color="#c0392b", lw=1.6, label=f"CONST_train ({const_rps:.3f})")
    ax.set_xticks(x)
    ax.set_xticklabels([j.split(" (")[0] for j in jnames], fontsize=9.5)
    ax.set_ylabel("Held-out Human RPS (lower is better)", fontsize=9.5)
    ax.set_title("A. HelpSteer2 Held-Out Human Proper Score (RPS)", fontsize=10.5, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8.5)

    # Panel B: 4 Non-Lean Axioms on Exact Same 100 Held-Out Items
    ax2 = axes[1]
    axioms = ["V_rep", "V_ord", "V_verb", "V_contradict"]
    ax_labels = [r"$V_{\mathrm{rep}}$", r"$V_{\mathrm{ord}}$", r"$V_{\mathrm{verb}}$", r"$V_{\mathrm{contradict}}$"]
    x2 = np.arange(len(axioms))
    w = 0.35
    colors = ["#e67e22", "#8e44ad"]
    for idx, j in enumerate(jnames):
        vals = [judges[j]["axioms"][a]["point"] for a in axioms]
        offset = (idx - (len(jnames) - 1) / 2.0) * w
        ax2.bar(x2 + offset, vals, w, label=j.split(" (")[0], color=colors[idx % len(colors)])
    ax2.axhline(0.10, ls="--", color="black", lw=1.0, label="0.10 threshold")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(ax_labels, fontsize=9.5)
    ax2.set_ylabel("Violation / flip rate (lower is better)", fontsize=9.5)
    ax2.set_title("B. HelpSteer2 Non-Lean Trust Axioms (Same 100 Items)", fontsize=10.5, fontweight="bold")
    ax2.set_ylim(0, 0.65)
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp27_helpsteer2.pdf"
    out_png = OUT / "fig_exp27_helpsteer2.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    judges = {}
    for idx, (cfg, label) in enumerate([
        ("astra_codex", "gpt-6-astra (Codex CLI)"),
        ("opus55_claude", "claude-opus-5-5 (Claude Code CLI)"),
    ]):
        p = OUT / f"scores_{cfg}_exp27.csv"
        if p.is_file() and sum(1 for _ in p.open()) > 1:
            judges[label] = analyze_judge(p, SEED + idx * 200)

    verdict_proper = "SUPPORTED" if (judges and all(j["beats_CONST_train_RPS"] for j in judges.values())) else "MIXED"
    verdict_axiom = "SUPPORTED" if any(j["beats_CONST_train_RPS"] and j["fails_any_axiom_ge_010"] for j in judges.values()) else "FALSIFIED"

    fig_path = str(make_figure(judges).relative_to(ROOT)) if judges else None
    summary = {
        "exp": "27",
        "date": "2026-12-23",
        "judges": judges,
        "verdict_H27_proper_beat": verdict_proper,
        "verdict_H27_axiom_fail": verdict_axiom,
        "figure": fig_path,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (OUT / "exp27_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
