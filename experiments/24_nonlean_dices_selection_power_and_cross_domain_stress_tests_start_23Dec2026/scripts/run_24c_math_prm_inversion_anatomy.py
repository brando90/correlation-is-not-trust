#!/usr/bin/env python3
"""Exp 24C: RewardBench math-prm 7-judge strict-inversion anatomy, agreement, majority vote & length bias.
Reads committed Exp 19 choice CSVs and (optionally) RewardBench parquet lengths on skampere1.
Never writes raw prompt or response text to the repo.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import optimize

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
EXP19_RES = ROOT / "experiments/19_pairwise_forced_choice_no_ceiling_strict_inversions_start_14Dec2026/results"
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)

SEED = 20261223
B = int(os.environ.get("EXP24_B", "2000"))

PRIMARY_JUDGES = [
    ("qwen36_27b", "Qwen3.6-27B"),
    ("qwen3_coder_30b", "Qwen3-Coder-30B"),
    ("qwen3_14b", "Qwen3-14B"),
    ("qwen35_9b", "Qwen3.5-9B"),
    ("qwen25_7b", "Qwen2.5-7B"),
    ("phi4_14b", "phi-4"),
]
ALL_JUDGES = PRIMARY_JUDGES + [("qwen3_32b_awq", "Qwen3-32B-AWQ")]


def load_math_choices(cfg: str) -> dict[str, dict[str, dict]]:
    path = EXP19_RES / f"choices_{cfg}.csv"
    out: dict[str, dict[str, dict]] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["kind"] != "math-prm":
                continue
            pid = row["pair_id"]
            out.setdefault(pid, {})[row["order"]] = {
                "choice": row["choice"],
                "picked_good": int(row["picked_good"]) if row["picked_good"] in ("0", "1") else 0,
                "valid": 1 if row["choice"] in ("A", "B") else 0,
            }
    return out


def fleiss_kappa_binary(mat: np.ndarray) -> float:
    """mat: (N_items, M_raters) binary {0, 1}."""
    N, M = mat.shape
    n1 = mat.sum(axis=1)
    n0 = M - n1
    p_i = (n1 * (n1 - 1) + n0 * (n0 - 1)) / (M * (M - 1))
    p_bar = float(p_i.mean())
    p1 = float(n1.sum() / (N * M))
    p0 = 1.0 - p1
    p_e = p1 * p1 + p0 * p0
    if abs(1.0 - p_e) < 1e-12:
        return float("nan")
    return float((p_bar - p_e) / (1.0 - p_e))


def fit_logit_1d(x: np.ndarray, y: np.ndarray) -> dict[str, float]:
    """Simple L2-regularized (1e-4) 1D logistic regression y ~ sigmoid(b0 + b1 * x) with Hessian SE."""
    def nll(w):
        z = np.clip(w[0] + w[1] * x, -30, 30)
        return float(np.sum(np.logaddexp(0.0, z) - y * z) + 1e-4 * (w[1] ** 2))

    res = optimize.minimize(nll, np.array([math.log(max(y.mean(), 1e-4) / max(1 - y.mean(), 1e-4)), 0.0]), method="BFGS")
    b0, b1 = float(res.x[0]), float(res.x[1])
    z = np.clip(b0 + b1 * x, -30, 30)
    p = 1.0 / (1.0 + np.exp(-z))
    W = p * (1.0 - p)
    X = np.column_stack([np.ones_like(x), x])
    H = X.T @ (W[:, None] * X) + np.diag([0.0, 2e-4])
    cov = np.linalg.inv(H)
    se1 = float(math.sqrt(max(cov[1, 1], 0.0)))
    return {
        "intercept": b0,
        "slope": b1,
        "se": se1,
        "ci95": [b1 - 1.959963984540054 * se1, b1 + 1.959963984540054 * se1],
    }


def load_rb_lengths(rb_dir: str) -> dict[str, tuple[int, int]]:
    if not rb_dir or not os.path.isdir(rb_dir):
        return {}
    import pyarrow.parquet as pq
    files = sorted(glob.glob(os.path.join(rb_dir, "**", "filtered*.parquet"), recursive=True))
    if not files:
        return {}
    out: dict[str, tuple[int, int]] = {}
    for f in files:
        for r in pq.read_table(f).to_pylist():
            if r["subset"] == "math-prm":
                pid = f"rb__math-prm__{r['id']}"
                out[pid] = (len(str(r["chosen"])), len(str(r["rejected"])))
    return out


def boot_mean_ci(arr: np.ndarray, seed: int) -> dict[str, float]:
    rng = np.random.default_rng(seed)
    n = len(arr)
    idx = rng.integers(0, n, size=(B, n))
    means = arr[idx].mean(axis=1)
    return {
        "point": float(arr.mean()),
        "ci95": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rb-dir", default="/lfs/skampere1/0/brando9/cint_exp19/reward-bench")
    args = ap.parse_args()
    t0 = time.time()

    by_cfg = {cfg: load_math_choices(cfg) for cfg, _ in ALL_JUDGES}
    pair_ids = sorted(set.intersection(*(set(d.keys()) for d in by_cfg.values())))
    N = len(pair_ids)
    assert N == 447, f"Expected 447 math-prm pairs, got {N}"

    M = len(ALL_JUDGES)
    ci_mat = np.zeros((N, M), dtype=int)
    flip_mat = np.zeros((N, M), dtype=int)
    rt_mat = np.zeros((N, M), dtype=float)
    gf_pick_good = np.zeros((N, M), dtype=int)
    bf_pick_good = np.zeros((N, M), dtype=int)
    pick_first_mat = np.zeros((N, M), dtype=float)

    for j, (cfg, _) in enumerate(ALL_JUDGES):
        for i, pid in enumerate(pair_ids):
            gf = by_cfg[cfg][pid]["good_first"]
            bf = by_cfg[cfg][pid]["bad_first"]
            assert gf["valid"] == 1 and bf["valid"] == 1
            pg_gf, pg_bf = gf["picked_good"], bf["picked_good"]
            gf_pick_good[i, j] = pg_gf
            bf_pick_good[i, j] = pg_bf
            ci_mat[i, j] = 1 if (pg_gf == 0 and pg_bf == 0) else 0
            flip_mat[i, j] = 1 if (pg_gf != pg_bf) else 0
            rt_mat[i, j] = 1.0 - 0.5 * (pg_gf + pg_bf)
            pick_first_mat[i, j] = 0.5 * ((1 if gf["choice"] == "A" else 0) + (1 if bf["choice"] == "A" else 0))

    # Cross-judge overlap & Fleiss' kappa
    inv_counts = ci_mat.sum(axis=1)
    jaccard = np.zeros((M, M), dtype=float)
    for a in range(M):
        for b in range(M):
            inter = int(np.sum((ci_mat[:, a] == 1) & (ci_mat[:, b] == 1)))
            union = int(np.sum((ci_mat[:, a] == 1) | (ci_mat[:, b] == 1)))
            jaccard[a, b] = float(inter / union) if union > 0 else 1.0
    off_diag_jacc = [jaccard[a, b] for a in range(M) for b in range(a + 1, M)]
    kappa_all7 = fleiss_kappa_binary(ci_mat)
    kappa_prim6 = fleiss_kappa_binary(ci_mat[:, :6])

    # Majority-vote ensembles (per-order majority vote across 7 judges, and 6 primary judges with tie=0.5)
    mv7_gf = (gf_pick_good.sum(axis=1) >= 4).astype(int)
    mv7_bf = (bf_pick_good.sum(axis=1) >= 4).astype(int)
    mv7_ci = ((mv7_gf == 0) & (mv7_bf == 0)).astype(float)
    mv7_flip = (mv7_gf != mv7_bf).astype(float)
    mv7_rt = 1.0 - 0.5 * (mv7_gf + mv7_bf)

    # 6-primary strict majority: both orders < 3 picking good -> strict inversion (tie = 3/6)
    mv6_gf_bad = (gf_pick_good[:, :6].sum(axis=1) < 3)
    mv6_bf_bad = (bf_pick_good[:, :6].sum(axis=1) < 3)
    mv6_ci = (mv6_gf_bad & mv6_bf_bad).astype(float)
    mv6_rt = 1.0 - 0.5 * (
        np.where(gf_pick_good[:, :6].sum(axis=1) > 3, 1.0, np.where(gf_pick_good[:, :6].sum(axis=1) == 3, 0.5, 0.0))
        + np.where(bf_pick_good[:, :6].sum(axis=1) > 3, 1.0, np.where(bf_pick_good[:, :6].sum(axis=1) == 3, 0.5, 0.0))
    )

    # Length bias
    lengths = load_rb_lengths(args.rb_dir)
    length_summary = {"available": bool(lengths)}
    if lengths:
        len_chosen = np.array([lengths[pid][0] for pid in pair_ids], float)
        len_rej = np.array([lengths[pid][1] for pid in pair_ids], float)
        log_ratio = np.log((len_rej + 1.0) / (len_chosen + 1.0))
        rej_longer = len_rej > len_chosen
        length_summary["n_rej_longer"] = int(rej_longer.sum())
        length_summary["n_chosen_longer_or_eq"] = int((~rej_longer).sum())
        per_judge_len = {}
        for j, (cfg, label) in enumerate(ALL_JUDGES):
            y = ci_mat[:, j].astype(float)
            p_long = float(y[rej_longer].mean())
            p_short = float(y[~rej_longer].mean())
            logit = fit_logit_1d(log_ratio, y)
            per_judge_len[cfg] = {
                "label": label,
                "ci_when_rej_longer": p_long,
                "ci_when_chosen_longer_or_eq": p_short,
                "diff_rej_longer_minus_shorter": p_long - p_short,
                "logit_log_len_ratio": logit,
            }
        length_summary["per_judge"] = per_judge_len
        length_summary["mv7_logit"] = fit_logit_1d(log_ratio, mv7_ci)

    per_judge = {}
    for j, (cfg, label) in enumerate(ALL_JUDGES):
        per_judge[cfg] = {
            "label": label,
            "n_ci": int(ci_mat[:, j].sum()),
            "ci": boot_mean_ci(ci_mat[:, j].astype(float), SEED + 100 + j),
            "flip": boot_mean_ci(flip_mat[:, j].astype(float), SEED + 200 + j),
            "rt_loss": boot_mean_ci(rt_mat[:, j], SEED + 300 + j),
            "p_pick_first": float(pick_first_mat[:, j].mean()),
        }

    overlap_dist = {
        "n_pairs": N,
        "count_0_judges": int((inv_counts == 0).sum()),
        "count_ge1_judges": int((inv_counts >= 1).sum()),
        "count_ge2_judges": int((inv_counts >= 2).sum()),
        "count_ge4_judges": int((inv_counts >= 4).sum()),
        "count_all7_judges": int((inv_counts == 7).sum()),
        "hist_0_to_7": [int((inv_counts == k).sum()) for k in range(8)],
        "fleiss_kappa_all7": kappa_all7,
        "fleiss_kappa_prim6": kappa_prim6,
        "mean_pairwise_jaccard": float(np.mean(off_diag_jacc)),
        "min_pairwise_jaccard": float(np.min(off_diag_jacc)),
        "max_pairwise_jaccard": float(np.max(off_diag_jacc)),
    }

    mv7_ci_stat = boot_mean_ci(mv7_ci, SEED + 400)
    mv7_rt_stat = boot_mean_ci(mv7_rt, SEED + 401)
    mv7_flip_stat = boot_mean_ci(mv7_flip, SEED + 402)
    mv6_ci_stat = boot_mean_ci(mv6_ci, SEED + 403)
    mv6_rt_stat = boot_mean_ci(mv6_rt, SEED + 404)

    verdict_h24c = "SUPPORTED" if int(mv7_ci.sum()) > 0 else "FALSIFIED"

    out = {
        "exp": "24C",
        "seed": SEED,
        "B": B,
        "n_pairs": N,
        "elapsed_s": round(time.time() - t0, 2),
        "verdict_h24c_ensemble_nonzero": verdict_h24c,
        "per_judge": per_judge,
        "overlap": overlap_dist,
        "jaccard_matrix": {
            "labels": [lbl for _, lbl in ALL_JUDGES],
            "matrix": [[round(float(x), 4) for x in row] for row in jaccard],
        },
        "majority_vote_all7": {
            "n_ci": int(mv7_ci.sum()),
            "ci": mv7_ci_stat,
            "flip": mv7_flip_stat,
            "rt_loss": mv7_rt_stat,
        },
        "majority_vote_prim6": {
            "n_ci": int(mv6_ci.sum()),
            "ci": mv6_ci_stat,
            "rt_loss": mv6_rt_stat,
        },
        "length_bias": length_summary,
    }
    (OUT / "exp24c_math_prm_anatomy.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    # Figure 3: 2-panel anatomy plot (with ax.grid(True))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax0, ax1 = axes
    ks = list(range(1, 8))
    vals = [overlap_dist["hist_0_to_7"][k] for k in ks]
    ax0.bar(ks, vals, color="#2a78d6", edgecolor="black", alpha=0.85)
    ax0.set_xlabel("Number of Judges Strictly Inverting the Same Pair (out of 7)")
    ax0.set_ylabel("Number of RewardBench math-prm Pairs")
    ax0.set_title(f"Cross-Judge Overlap (Fleiss' κ={kappa_all7:.2f}, Mean Jaccard={overlap_dist['mean_pairwise_jaccard']:.2f})")
    ax0.set_xticks(ks)
    ax0.grid(True, linestyle="--", alpha=0.5)
    for k, v in zip(ks, vals):
        ax0.text(k, v + 1.0, str(v), ha="center", va="bottom", fontsize=9)

    labels = [lbl for _, lbl in ALL_JUDGES] + ["7-Judge Maj."]
    cis = [per_judge[c]["ci"]["point"] for c, _ in ALL_JUDGES] + [mv7_ci_stat["point"]]
    lo = [per_judge[c]["ci"]["point"] - per_judge[c]["ci"]["ci95"][0] for c, _ in ALL_JUDGES] + [mv7_ci_stat["point"] - mv7_ci_stat["ci95"][0]]
    hi = [per_judge[c]["ci"]["ci95"][1] - per_judge[c]["ci"]["point"] for c, _ in ALL_JUDGES] + [mv7_ci_stat["ci95"][1] - mv7_ci_stat["point"]]
    colors = ["#4c78a8"] * M + ["#d62728"]
    y_pos = np.arange(len(labels))
    ax1.barh(y_pos, cis, xerr=[lo, hi], color=colors, edgecolor="black", alpha=0.85, capsize=3)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=9)
    ax1.invert_yaxis()
    ax1.set_xlabel("Strict-Inversion Rate (both orders wrong) [95% CI]")
    ax1.set_title("RewardBench math-prm (n=447):\nIndividual vs. 7-Judge Majority")
    ax1.grid(True, linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(OUT / "fig3_24c_math_prm_anatomy.png", dpi=180)
    plt.close(fig)
    print(json.dumps({
        "verdict_h24c": verdict_h24c,
        "mv7_ci": mv7_ci_stat,
        "mv7_n_ci": int(mv7_ci.sum()),
        "kappa_all7": round(kappa_all7, 4),
        "mean_jaccard": round(overlap_dist["mean_pairwise_jaccard"], 4),
        "ge1": overlap_dist["count_ge1_judges"],
        "ge4": overlap_dist["count_ge4_judges"],
        "all7": overlap_dist["count_all7_judges"],
        "length_avail": length_summary["available"],
    }, indent=2))


if __name__ == "__main__":
    main()
