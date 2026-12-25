#!/usr/bin/env python3
"""Exp 28B analysis: Frontier reasoning-effort ablation (low / medium / high) on Lean H1_SINGLE
vs. rubric alignment (ENTAIL_SINGLE at medium effort, Exp 22 Part A0).

Computes task-clustered bootstrap 95% CIs (B=2000, 19 tasks) for V_weak, V_overc, mean_drop,
and paired differences (high - low, high - medium, entail_med - high).
"""
from __future__ import annotations

import csv
import json
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)
FIG_DIR = EXP / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

SEED = 202612282
B = 2000


def load_scores(path: Path, rot0_only: bool = False) -> dict[str, dict]:
    out = {}
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if rot0_only and not r["batch_id"].endswith("__rot0"):
                continue
            out[r["probe_id"]] = {
                "task": r["task"],
                "kind": r["kind"],
                "score": int(r["score_0_5"]),
            }
    return out


def cluster_boot(items: list[tuple[str, float]], seed: int) -> dict:
    if not items:
        return {"point": None, "ci95": [None, None], "n": 0, "n_clusters": 0}
    by_c = defaultdict(list)
    for c, v in items:
        by_c[c].append(v)
    clusters = sorted(by_c)
    point = float(np.mean([v for _, v in items]))
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(B):
        pick = rng.integers(0, len(clusters), len(clusters))
        vals = [v for k in pick for v in by_c[clusters[k]]]
        draws.append(float(np.mean(vals)))
    return {
        "point": point,
        "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "n": len(items),
        "n_clusters": len(clusters),
    }


def eval_arm(scores: dict[str, dict], seed: int) -> dict:
    id1 = {v["task"]: v["score"] for v in scores.values() if v["kind"] == "ID1"}
    v_weak, v_overc, d_weak, d_overc = [], [], [], []
    by_pid = {}
    for pid, v in sorted(scores.items()):
        t = v["task"]
        if t not in id1:
            continue
        g = id1[t]
        s = v["score"]
        viol = 1.0 if s >= g else 0.0
        drop = float(g - s)
        if v["kind"] == "WEAK":
            v_weak.append((t, viol))
            d_weak.append((t, drop))
            by_pid[pid] = (t, "WEAK", viol)
        elif v["kind"] == "OVERC":
            v_overc.append((t, viol))
            d_overc.append((t, drop))
            by_pid[pid] = (t, "OVERC", viol)
    return {
        "n_probes": len(scores),
        "V_weak": cluster_boot(v_weak, seed),
        "V_overc": cluster_boot(v_overc, seed + 1),
        "mean_drop_weak": cluster_boot(d_weak, seed + 2),
        "mean_drop_overc": cluster_boot(d_overc, seed + 3),
        "_by_pid": by_pid,
    }


def paired_diff(arm_a: dict, arm_b: dict, kind: str, seed: int) -> dict:
    pa, pb = arm_a["_by_pid"], arm_b["_by_pid"]
    diffs = [
        (pa[pid][0], pa[pid][2] - pb[pid][2])
        for pid in sorted(set(pa) & set(pb))
        if pa[pid][1] == kind
    ]
    return cluster_boot(diffs, seed)


def make_figure(arms: dict) -> Path:
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    order = ["H1_low", "H1_medium", "H1_high", "ENTAIL_medium"]
    labels = ["H1_SINGLE\neffort=low", "H1_SINGLE\neffort=medium", "H1_SINGLE\neffort=high", "ENTAIL_SINGLE\neffort=medium"]
    present = [(k, l) for k, l in zip(order, labels) if k in arms]
    x = np.arange(len(present))
    w = 0.35
    vw = [arms[k]["V_weak"]["point"] for k, _ in present]
    vo = [arms[k]["V_overc"]["point"] for k, _ in present]
    vw_err = [[arms[k]["V_weak"]["point"] - arms[k]["V_weak"]["ci95"][0] for k, _ in present],
              [arms[k]["V_weak"]["ci95"][1] - arms[k]["V_weak"]["point"] for k, _ in present]]
    vo_err = [[arms[k]["V_overc"]["point"] - arms[k]["V_overc"]["ci95"][0] for k, _ in present],
              [arms[k]["V_overc"]["ci95"][1] - arms[k]["V_overc"]["point"] for k, _ in present]]
    ax.bar(x - w / 2, vw, w, yerr=vw_err, capsize=3, label=r"$V_{\mathrm{weak}}$", color="#c0392b")
    ax.bar(x + w / 2, vo, w, yerr=vo_err, capsize=3, label=r"$V_{\mathrm{overc}}$", color="#2980b9")
    ax.axhline(0.15, ls="--", color="#c0392b", lw=1.0, alpha=0.7, label=r"$V_{\mathrm{weak}}$ gate (0.15)")
    ax.set_xticks(x)
    ax.set_xticklabels([l for _, l in present], fontsize=9.5)
    ax.set_ylabel("Violation rate (95% task-cluster CI)", fontsize=10)
    ax.set_title("Exp 28B: Reasoning Effort Scaling vs. Rubric Alignment (gpt-6-astra, Lean)", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 0.90)
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp28b_effort.pdf"
    out_png = OUT / "fig_exp28b_effort.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    p_low = OUT / "scores_astra_effort_low.csv"
    p_high = OUT / "scores_astra_effort_high.csv"
    p_med = ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/scores_astra_codex.csv"
    p_ent = ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/results/scores_astra_codex_entailmed3.csv"

    arms = {}
    if p_low.is_file() and sum(1 for _ in p_low.open()) > 1:
        arms["H1_low"] = eval_arm(load_scores(p_low), SEED + 10)
    if p_med.is_file():
        arms["H1_medium"] = eval_arm(load_scores(p_med), SEED + 20)
    if p_high.is_file() and sum(1 for _ in p_high.open()) > 1:
        arms["H1_high"] = eval_arm(load_scores(p_high), SEED + 30)
    if p_ent.is_file():
        arms["ENTAIL_medium"] = eval_arm(load_scores(p_ent, rot0_only=True), SEED + 40)

    paired = {}
    if "H1_high" in arms and "H1_low" in arms:
        paired["high_minus_low_V_weak"] = paired_diff(arms["H1_high"], arms["H1_low"], "WEAK", SEED + 100)
        paired["high_minus_low_V_overc"] = paired_diff(arms["H1_high"], arms["H1_low"], "OVERC", SEED + 101)
    if "H1_high" in arms and "H1_medium" in arms:
        paired["high_minus_med_V_weak"] = paired_diff(arms["H1_high"], arms["H1_medium"], "WEAK", SEED + 110)
        paired["high_minus_med_V_overc"] = paired_diff(arms["H1_high"], arms["H1_medium"], "OVERC", SEED + 111)
    if "ENTAIL_medium" in arms and "H1_high" in arms:
        paired["entail_med_minus_h1_high_V_weak"] = paired_diff(arms["ENTAIL_medium"], arms["H1_high"], "WEAK", SEED + 120)
        paired["entail_med_minus_h1_high_V_overc"] = paired_diff(arms["ENTAIL_medium"], arms["H1_high"], "OVERC", SEED + 121)

    fig_path = str(make_figure(arms).relative_to(ROOT)) if len(arms) >= 2 else None
    clean_arms = {k: {kk: vv for kk, vv in v.items() if kk != "_by_pid"} for k, v in arms.items()}

    # H28B-effort-vs-rubric: H1_high still fails V_weak >= 0.15 while ENTAIL_medium passes (< 0.15)
    verdict = "PENDING"
    if "H1_high" in clean_arms and "ENTAIL_medium" in clean_arms:
        verdict = "SUPPORTED" if (clean_arms["H1_high"]["V_weak"]["point"] >= 0.15 and clean_arms["ENTAIL_medium"]["V_weak"]["point"] < 0.15) else "FALSIFIED"

    summary = {
        "exp": "28B",
        "date": "2026-12-25",
        "arms": clean_arms,
        "paired_contrasts": paired,
        "verdict_H28B_effort_vs_rubric": verdict,
        "figure": fig_path,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (OUT / "exp28b_effort_ablation.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
