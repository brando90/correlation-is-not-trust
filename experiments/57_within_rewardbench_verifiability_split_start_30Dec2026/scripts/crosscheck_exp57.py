#!/usr/bin/env python3
"""Independent point-estimate crosscheck for Exp 57."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def load_map(csv_path: Path):
    mp = defaultdict(dict)
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            mp[r["pair_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
    return mp


def check_arm(rows, csv_path, ref_block):
    mp = load_map(csv_path)
    acc1, sw_lo = [], []
    for r in rows:
        d = mp[r["pair_id"]]
        ws4 = [int(d[(ro, ls, 0)]["winner_side"]) for ro in (0, 1) for ls in (0, 1)]
        acc1.append(float(np.mean([1.0 if w == 1 else (0.0 if w == 2 else 0.5) for w in ws4])))
        r00, rep = d[(0, 0, 0)], d[(0, 0, 1)]
        rhi = 1.0
        if int(r00["valid"]) and int(rep["valid"]):
            rhi = 1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0
        lo_vals = []
        for ro in (0, 1):
            a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
            if int(a["valid"]) and int(b["valid"]):
                lo_vals.append(1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0)
            else:
                lo_vals.append(0.0)
        sw_lo.append(float(np.mean(lo_vals)) - rhi)
    return {
        "acc_diff": abs(float(np.mean(acc1)) - ref_block["acc_1call"]),
        "sw_diff": abs(float(np.mean(sw_lo)) - ref_block["excess_lo"]),
    }


def main():
    summary = json.loads((RES / "summary_exp57.json").read_text())
    checks = {}
    for arm, labels in (
        ("verifiable", "verifiable_labels_100.csv"),
        ("preference", "preference_labels_100.csv"),
    ):
        rows = list(csv.DictReader((RES / labels).open(newline="", encoding="utf-8")))
        for reg in ("bare_nothink", "native_think"):
            checks[f"{arm}_{reg}"] = check_arm(
                rows, RES / f"{arm}_qwen3_14b_{reg}.csv", summary["arms"][arm][reg]
            )
    max_diff = max(v for block in checks.values() for v in block.values())
    out = {"max_diff": max_diff, "passed_1e-4": max_diff < 1e-4, "checks": checks}
    (RES / "verification_exp57.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    assert out["passed_1e-4"], f"Crosscheck failed: max_diff={max_diff}"


if __name__ == "__main__":
    main()
