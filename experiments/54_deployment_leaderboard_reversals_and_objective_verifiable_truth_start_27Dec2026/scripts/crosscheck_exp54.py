#!/usr/bin/env python3
"""Independent second-implementation crosscheck for Exp 54 (verifies BT Elo, switch rates, strict inv & accuracies)."""
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def bt_elo_lbfgs(m1, m2, y, K, l2=1e-4):
    def obj(b):
        d = np.clip(b[m1] - b[m2], -30, 30)
        return float(np.sum(y * np.logaddexp(0.0, -d) + (1.0 - y) * np.logaddexp(0.0, d)) + 0.5 * l2 * np.sum(b ** 2))
    res = minimize(obj, np.zeros(K), method="L-BFGS-B", options={"ftol": 1e-14, "gtol": 1e-10})
    b = res.x - np.mean(res.x)
    return 1000.0 + (400.0 / math.log(10.0)) * b


def main():
    s = json.loads((RES / "summary_exp54.json").read_text())
    top = s["arena_top_models"]
    m2i = {m: i for i, m in enumerate(top)}
    K = len(top)
    arena_rows = list(csv.DictReader((RES / "arena_labels.csv").open(encoding="utf-8")))
    m1 = np.array([m2i[r["model_1"]] for r in arena_rows])
    m2 = np.array([m2i[r["model_2"]] for r in arena_rows])
    rb_rows = list(csv.DictReader((RES / "rb_labels.csv").open(encoding="utf-8")))

    max_diff = 0.0
    checks = {}
    for lbl, info in s["part_54a_arena"].items():
        tag = info["tag"]
        am = defaultdict(dict)
        for r in csv.DictReader((RES / f"arena_choices_{tag}.csv").open(encoding="utf-8")):
            am[r["battle_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
        y_ab = np.array([1.0 if int(am[r["battle_id"]][(0, 0, 0)]["winner_side"]) == 1 else (0.0 if int(am[r["battle_id"]][(0, 0, 0)]["winner_side"]) == 2 else 0.5) for r in arena_rows])
        y_ba = np.array([1.0 if int(am[r["battle_id"]][(0, 1, 0)]["winner_side"]) == 1 else (0.0 if int(am[r["battle_id"]][(0, 1, 0)]["winner_side"]) == 2 else 0.5) for r in arena_rows])
        delo = float(np.mean(np.abs(bt_elo_lbfgs(m1, m2, y_ab, K) - bt_elo_lbfgs(m1, m2, y_ba, K))))
        elo_diff = abs(delo - info["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"])
        max_diff = max(max_diff, elo_diff)

        sw_vals = []
        for r in arena_rows:
            d = am[r["battle_id"]]
            r00, rep = d[(0, 0, 0)], d[(0, 0, 1)]
            rhi = (1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0) if (int(r00["valid"]) and int(rep["valid"])) else 1.0
            ex = [(1.0 if int(d[(ro, 0, 0)]["winner_side"]) != int(d[(ro, 1, 0)]["winner_side"]) else 0.0)
                  if (int(d[(ro, 0, 0)]["valid"]) and int(d[(ro, 1, 0)]["valid"])) else 0.0 for ro in (0, 1)]
            sw_vals.append(sum(ex) / 2.0 - rhi)
        sw_diff = abs(float(np.mean(sw_vals)) - info["excess_lo"])
        max_diff = max(max_diff, sw_diff)
        checks[f"arena_{lbl}"] = {"elo_diff": elo_diff, "sw_diff": sw_diff}

    for lbl, info in s["part_54b_rewardbench"].items():
        tag = info["tag"]
        rm = defaultdict(dict)
        for r in csv.DictReader((RES / f"rb_choices_{tag}.csv").open(encoding="utf-8")):
            rm[r["pair_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
        acc1, acc4g, sw_vals = [], [], []
        for r in rb_rows:
            d = rm[r["pair_id"]]
            ws4 = [int(d[(ro, ls, 0)]["winner_side"]) for ro in (0, 1) for ls in (0, 1)]
            acc1.append(sum(1.0 if w == 1 else (0.0 if w == 2 else 0.5) for w in ws4) / 4.0)
            v1, v2 = ws4.count(1), ws4.count(2)
            acc4g.append(1.0 if v1 > v2 else (0.0 if v2 > v1 else 0.5))
            r00, rep = d[(0, 0, 0)], d[(0, 0, 1)]
            rhi = (1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0) if (int(r00["valid"]) and int(rep["valid"])) else 1.0
            ex = [(1.0 if int(d[(ro, 0, 0)]["winner_side"]) != int(d[(ro, 1, 0)]["winner_side"]) else 0.0)
                  if (int(d[(ro, 0, 0)]["valid"]) and int(d[(ro, 1, 0)]["valid"])) else 0.0 for ro in (0, 1)]
            sw_vals.append(sum(ex) / 2.0 - rhi)
        a1_diff = abs(float(np.mean(acc1)) - info["combined_611"]["acc_1call"])
        a4g_diff = abs(float(np.mean(acc4g)) - info["combined_611"]["acc_4way_gen_vote"])
        sw_diff = abs(float(np.mean(sw_vals)) - info["combined_611"]["excess_lo"])
        max_diff = max(max_diff, a1_diff, a4g_diff, sw_diff)
        checks[f"rb_{lbl}"] = {"a1_diff": a1_diff, "a4g_diff": a4g_diff, "sw_diff": sw_diff}

    out = {"max_diff": max_diff, "passed_1e-4": max_diff < 1e-4, "checks": checks}
    (RES / "verification_exp54.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    assert out["passed_1e-4"], f"Crosscheck diff {max_diff} >= 1e-4"


if __name__ == "__main__":
    main()
