#!/usr/bin/env python3
"""Exp 28B analysis: Frontier reasoning-effort ablation (low / medium / high) on Lean H1_SINGLE
vs. rubric alignment (ENTAIL_SINGLE at medium effort, Exp 22 Part A0).

Computes task-clustered bootstrap 95% CIs (B=2000, 19 tasks) for V_weak, V_overc, mean_drop,
and paired differences (high - low, high - medium, entail_med - high).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import time
from collections import Counter, defaultdict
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


EXP10 = ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results"
EXP14 = ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/results"
MANIFEST = EXP10 / "probes_manifest_public.json"
# Frozen historical comparisons at 0e9c640. Their batch layouts differ from the effort runs.
BASELINES = {
    "H1_medium": (EXP10 / "scores_astra_codex.csv",
                  "cedaa9c2c1095511f4b87912b7b16d0552ee89a60cc101435022e7b937d0a953"),
    "ENTAIL_medium": (EXP14 / "scores_astra_codex_entailmed3.csv",
                      "ae461420bbf858eef622a437d438e39249a45e7cb5b2dcf4b3b82157ceb57cad"),
}
COLUMNS = ["effort", "batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]
COUNTS = {"ID1": 24, "WEAK": 57, "OVERC": 37}


def pinned_text(path: Path, digest: str) -> str:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Frozen input changed: {path.name}")
    return raw.decode("utf-8")


def effort_plan() -> dict[str, dict]:
    """Replay the Exp 10 probe writer and the Exp 28B four-item packing, without private text."""
    manifest = json.loads(pinned_text(MANIFEST, "d267bd0c3c9817b8a07f50b0ff26a723078632c1d225bb9946529850100012d7"))
    probes = sorted((p for p in manifest["probes"] if p["kind"] in COUNTS), key=lambda p: p["probe_id"])
    plan = {}
    for i, p in enumerate(probes):
        pid = p["probe_id"]
        plan[pid] = dict(batch_id=f"EFF_{i // 4:03d}", slot=str(i % 4 + 1), probe_id=pid,
                         kind=p["kind"], task=p["task"], item=p["item"] or "", level=str(p["level"] or 0))
    if Counter(r["kind"] for r in plan.values()) != COUNTS:
        raise ValueError("Invalid effort plan")
    return plan


def load_scores(path: Path, arm: str, plan: dict) -> dict[str, dict]:
    """Check exact presentation metadata before reducing scores to a probe map."""
    historical = arm in BASELINES
    if not historical and arm not in {"H1_low", "H1_high"}:
        raise ValueError(f"Unknown arm {arm}")
    text = pinned_text(path, BASELINES[arm][1]) if historical else path.read_text(encoding="utf-8")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != (COLUMNS[1:] if historical else COLUMNS):
        raise ValueError(f"{arm}: invalid header")
    out = {}
    for r in reader:
        pid = r["probe_id"]
        if historical:
            if arm == "ENTAIL_medium" and not r["batch_id"].endswith("__rot0"):
                continue
            if r["kind"] not in COUNTS:
                continue
            cols = COLUMNS[3:-1]  # Historical batch and slot are pinned separately.
        else:
            if r["effort"] != arm.removeprefix("H1_"):
                raise ValueError(f"{arm}: wrong effort")
            cols = COLUMNS[1:-1]
        if pid not in plan or None in r or any(r[k] != plan[pid][k] for k in cols):
            raise ValueError(f"{arm}: invalid presentation at CSV line {reader.line_num}")
        if pid in out:
            raise ValueError(f"{arm}: duplicate probe")
        if r["score_0_5"] not in {"0", "1", "2", "3", "4", "5"}:
            raise ValueError(f"{arm}: invalid score")
        out[pid] = {"task": r["task"], "kind": r["kind"], "score": int(r["score_0_5"])}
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
    strict_weak, strict_overc = [], []
    by_pid = {}
    for pid, v in sorted(scores.items()):
        t = v["task"]
        if t not in id1:
            raise ValueError("Missing reference score")
        g = id1[t]
        s = v["score"]
        viol = 1.0 if s >= g else 0.0
        strict = float(s > g)
        drop = float(g - s)
        if v["kind"] == "WEAK":
            v_weak.append((t, viol))
            strict_weak.append((t, strict))
            d_weak.append((t, drop))
            by_pid[pid] = (t, "WEAK", viol, strict)
        elif v["kind"] == "OVERC":
            v_overc.append((t, viol))
            strict_overc.append((t, strict))
            d_overc.append((t, drop))
            by_pid[pid] = (t, "OVERC", viol, strict)
    return {
        "n_probes": len(scores),
        "V_weak": cluster_boot(v_weak, seed),
        "V_overc": cluster_boot(v_overc, seed + 1),
        "V_weak_strict": cluster_boot(strict_weak, seed),
        "V_overc_strict": cluster_boot(strict_overc, seed + 1),
        "mean_drop_weak": cluster_boot(d_weak, seed + 2),
        "mean_drop_overc": cluster_boot(d_overc, seed + 3),
        "_by_pid": by_pid,
    }


def paired_diff(arm_a: dict, arm_b: dict, kind: str, seed: int, strict: bool = False) -> dict:
    pa, pb = arm_a["_by_pid"], arm_b["_by_pid"]
    if pa.keys() != pb.keys() or any(pa[k][:2] != pb[k][:2] for k in pa):
        raise ValueError("Unmatched comparison")
    idx = 3 if strict else 2
    diffs = [
        (pa[pid][0], pa[pid][idx] - pb[pid][idx])
        for pid in sorted(pa)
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
    ax.set_ylim(0, 1.05)
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8.5)
    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp28b_effort.pdf"
    out_png = OUT / "fig_exp28b_effort.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def analyze(directory: Path) -> dict:
    plan = effort_plan()
    files = {"H1_low": directory / "scores_astra_effort_low.csv",
             "H1_medium": BASELINES["H1_medium"][0],
             "H1_high": directory / "scores_astra_effort_high.csv",
             "ENTAIL_medium": BASELINES["ENTAIL_medium"][0]}
    arms, coverage = {}, {}
    for i, (name, path) in enumerate(files.items(), 1):
        rows = load_scores(path, name, plan) if path.is_file() else {}
        complete = rows.keys() == plan.keys()
        coverage[name] = {"observed": len(rows), "planned": len(plan), "complete": complete}
        if complete:
            arms[name] = eval_arm(rows, SEED + 10 * i)

    paired = {}
    for left, right, prefix, offset in (
        ("H1_high", "H1_low", "high_minus_low", 100),
        ("H1_high", "H1_medium", "high_minus_med", 110),
        ("ENTAIL_medium", "H1_high", "entail_med_minus_h1_high", 120),
    ):
        if left in arms and right in arms:
            for j, kind in enumerate(("WEAK", "OVERC")):
                key = f"{prefix}_V_{kind.lower()}"
                for strict in (False, True):
                    paired[key + ("_strict" if strict else "")] = paired_diff(
                        arms[left], arms[right], kind, SEED + offset + j, strict)
    for arm in arms.values():
        del arm["_by_pid"]

    verdict = "PENDING"
    if len(arms) == len(files):
        if arms["H1_high"]["V_weak"]["point"] < 0.15:
            verdict = "FALSIFIED"
        elif arms["ENTAIL_medium"]["V_weak"]["point"] < 0.15:
            verdict = "SUPPORTED"
        else:
            verdict = "INCONCLUSIVE"
    return {"exp": "28B", "seed": SEED, "draws": B, "coverage": coverage, "arms": arms,
            "paired_contrasts": paired, "verdict_H28B_effort_vs_rubric": verdict}


def main():
    t0 = time.time()
    summary = analyze(OUT)
    summary["date"] = time.strftime("%m-%d-%Y")
    arms = summary["arms"]
    summary["figure"] = str(make_figure(arms).relative_to(ROOT)) if len(arms) == 4 else None
    summary["elapsed_s"] = round(time.time() - t0, 2)
    (OUT / "exp28b_effort_ablation.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
