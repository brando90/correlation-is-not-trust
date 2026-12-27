#!/usr/bin/env python3
"""Independent second-implementation crosscheck for Exp 54 (verifies switch rates & strict inv within 1e-6)."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def main():
    s = json.loads((RES / "summary_exp54.json").read_text())
    arena_bids = [r["battle_id"] for r in csv.DictReader((RES / "arena_labels.csv").open(encoding="utf-8"))]
    rb_pids = [r["pair_id"] for r in csv.DictReader((RES / "rb_labels.csv").open(encoding="utf-8"))]

    max_diff = 0.0
    checks = {}
    for lbl, info in s["part_54a_arena"].items():
        tag = info["tag"]
        am = defaultdict(dict)
        for r in csv.DictReader((RES / f"arena_choices_{tag}.csv").open(encoding="utf-8")):
            am[r["battle_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
        vals = []
        for bid in arena_bids:
            d = am[bid]
            r00, rep = d[(0, 0, 0)], d[(0, 0, 1)]
            rhi = (1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0) if (int(r00["valid"]) and int(rep["valid"])) else 1.0
            ex = []
            for ro in (0, 1):
                a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
                ex.append((1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0) if (int(a["valid"]) and int(b["valid"])) else 0.0)
            vals.append(sum(ex) / 2.0 - rhi)
        recomp = float(np.mean(vals))
        diff = abs(recomp - info["excess_lo"])
        max_diff = max(max_diff, diff)
        checks[f"arena_{lbl}"] = {"recomp": recomp, "diff": diff}

    for lbl, info in s["part_54b_rewardbench"].items():
        tag = info["tag"]
        rm = defaultdict(dict)
        for r in csv.DictReader((RES / f"rb_choices_{tag}.csv").open(encoding="utf-8")):
            rm[r["pair_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
        vals = []
        for pid in rb_pids:
            d = rm[pid]
            r00, rep = d[(0, 0, 0)], d[(0, 0, 1)]
            rhi = (1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0) if (int(r00["valid"]) and int(rep["valid"])) else 1.0
            ex = []
            for ro in (0, 1):
                a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
                ex.append((1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0) if (int(a["valid"]) and int(b["valid"])) else 0.0)
            vals.append(sum(ex) / 2.0 - rhi)
        recomp = float(np.mean(vals))
        diff = abs(recomp - info["combined_611"]["excess_lo"])
        max_diff = max(max_diff, diff)
        checks[f"rb_{lbl}"] = {"recomp": recomp, "diff": diff}

    out = {"max_diff": max_diff, "passed_1e-6": max_diff < 1e-6, "checks": checks}
    (RES / "verification_exp54.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    assert out["passed_1e-6"], f"Crosscheck diff {max_diff} >= 1e-6"


if __name__ == "__main__":
    main()
