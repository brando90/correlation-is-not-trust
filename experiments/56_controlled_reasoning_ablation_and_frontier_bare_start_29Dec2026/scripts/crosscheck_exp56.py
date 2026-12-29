#!/usr/bin/env python3
"""Independent second implementation crosscheck for Exp 56 (L-BFGS-B Bradley-Terry + direct switch & accuracy replay)."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def bt_lbfgsb(m1, m2, y, K, l2=1e-4):
    def obj(b):
        d = np.clip(b[m1] - b[m2], -30.0, 30.0)
        return float(np.sum(y * np.logaddexp(0.0, -d) + (1.0 - y) * np.logaddexp(0.0, d)) + 0.5 * l2 * np.sum(b * b))

    res = minimize(obj, np.zeros(K), method="L-BFGS-B", options={"ftol": 1e-13, "gtol": 1e-10})
    b = res.x - np.mean(res.x)
    return 1000.0 + (400.0 / math.log(10.0)) * b


def check_arena_arm(rows, csv_path, top_models, ref_block):
    m2i = {m: i for i, m in enumerate(top_models)}
    mp = defaultdict(dict)
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            mp[r["battle_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
    m1 = np.array([m2i[r["model_1"]] for r in rows])
    m2 = np.array([m2i[r["model_2"]] for r in rows])
    y_ab, y_ba, sw_lo = [], [], []
    for r in rows:
        d = mp[r["battle_id"]]
        r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
        y_ab.append(1.0 if int(r00["winner_side"]) == 1 else (0.0 if int(r00["winner_side"]) == 2 else 0.5))
        y_ba.append(1.0 if int(r01["winner_side"]) == 1 else (0.0 if int(r01["winner_side"]) == 2 else 0.5))
        rhi = (1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0) if (int(r00["valid"]) and int(rep["valid"])) else 1.0
        lo_vals = []
        for ro in (0, 1):
            a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
            lo_vals.append((1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0) if (int(a["valid"]) and int(b["valid"])) else 0.0)
        sw_lo.append(float(np.mean(lo_vals)) - rhi)
    ea = bt_lbfgsb(m1, m2, np.array(y_ab), len(top_models))
    eb = bt_lbfgsb(m1, m2, np.array(y_ba), len(top_models))
    mean_delo = float(np.mean(np.abs(ea - eb)))
    return {
        "elo_diff": abs(mean_delo - ref_block["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"]),
        "sw_diff": abs(float(np.mean(sw_lo)) - ref_block["excess_lo"]),
    }


def check_rb_arm(rows, csv_path, ref_block):
    mp = defaultdict(dict)
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            mp[r["pair_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
    acc1, acc4, sw_lo = [], [], []
    for r in rows:
        d = mp[r["pair_id"]]
        r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
        ws4 = [int(x["winner_side"]) for x in (r00, r01, r10, r11)]
        acc1.append(float(np.mean([1.0 if w == 1 else (0.0 if w == 2 else 0.5) for w in ws4])))
        v1, v2 = sum(w == 1 for w in ws4), sum(w == 2 for w in ws4)
        acc4.append(1.0 if v1 > v2 else (0.0 if v2 > v1 else 0.5))
        rhi = (1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0) if (int(r00["valid"]) and int(rep["valid"])) else 1.0
        lo_vals = []
        for ro in (0, 1):
            a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
            lo_vals.append((1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0) if (int(a["valid"]) and int(b["valid"])) else 0.0)
        sw_lo.append(float(np.mean(lo_vals)) - rhi)
    return {
        "a1_diff": abs(float(np.mean(acc1)) - ref_block["acc_combined_1call"]),
        "a4_diff": abs(float(np.mean(acc4)) - ref_block["acc_combined_4way_hard"]),
        "sw_diff": abs(float(np.mean(sw_lo)) - ref_block["excess_lo"]),
    }


def main():
    summary = json.loads((RES / "summary_exp56.json").read_text())
    manifest = json.loads((RES / "manifest.json").read_text())
    top_models = manifest["arena_top_models"]
    arena_400 = list(csv.DictReader((RES / "arena_labels_400.csv").open(newline="", encoding="utf-8")))
    arena_160 = [r for r in arena_400 if int(r["in_frontier_160"]) == 1]
    rb_200 = list(csv.DictReader((RES / "rb_labels_200.csv").open(newline="", encoding="utf-8")))

    checks = {}
    for mtag, mblock in summary["part56a_open_reasoning"].items():
        for reg, rblock in mblock["regimes"].items():
            checks[f"arena_{mtag}_{reg}"] = check_arena_arm(
                arena_400, RES / f"arena_{mtag}_{reg}.csv", top_models, rblock["arena_400"]
            )
            checks[f"rb_{mtag}_{reg}"] = check_rb_arm(
                rb_200, RES / f"rb_{mtag}_{reg}.csv", rblock["rb_200"]
            )
    if summary.get("part56b_frontier_bare_vs_cot"):
        checks["arena_gpt6_astra_bare_160"] = check_arena_arm(
            arena_160, RES / "arena_gpt6_astra_bare.csv", top_models,
            summary["part56b_frontier_bare_vs_cot"]["bare_arena_160"],
        )

    max_diff = max(v for block in checks.values() for v in block.values())
    out = {"max_diff": max_diff, "passed_1e-4": max_diff < 1e-4, "checks": checks}
    (RES / "verification_exp56.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    assert out["passed_1e-4"], f"Crosscheck failed: max_diff={max_diff}"


if __name__ == "__main__":
    main()
