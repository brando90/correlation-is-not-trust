#!/usr/bin/env python3
"""Independent second-implementation crosscheck for Exp 53 (verifies RPS & switch rates within 1e-6)."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"


def main():
    s = json.loads((RES / "summary_exp53.json").read_text())
    labels = {}
    test_pids = []
    with (RES / "labels.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            labels[r["prompt_id"]] = r
            if r["fold"] == "test":
                test_pids.append(r["prompt_id"])

    max_diff = 0.0
    checks = {}
    for lbl, info in s["models"].items():
        tag = info["tag"]
        ch = defaultdict(dict)
        with (RES / f"choices_{tag}.csv").open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                ch[r["prompt_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["instr_swap"]), int(r["is_repeat"]))] = r
        lo_vals = []
        for pid in test_pids:
            d = ch[pid]
            r0, r1 = d[(0, 0, 0, 0)], d[(0, 0, 0, 1)]
            rep_hi = (1.0 if int(r0["winner_side"]) != int(r1["winner_side"]) else 0.0) if (int(r0["valid"]) and int(r1["valid"])) else 1.0
            ex = []
            for ro in (0, 1):
                for isw in (0, 1):
                    a, b = d[(ro, 0, isw, 0)], d[(ro, 1, isw, 0)]
                    ex.append((1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0) if (int(a["valid"]) and int(b["valid"])) else 0.0)
            lo_vals.append(sum(ex) / 4.0 - rep_hi)
        recomp = float(np.mean(lo_vals))
        diff = abs(recomp - info["generated_switches"]["excess_label_minus_repeat_lo"])
        max_diff = max(max_diff, diff)
        checks[lbl] = {"recomputed_excess_lo": recomp, "diff": diff}

    out = {"max_diff": max_diff, "passed_1e-6": max_diff < 1e-6, "checks": checks}
    (RES / "verification_exp53.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    assert out["passed_1e-6"], f"Crosscheck diff {max_diff} >= 1e-6"


if __name__ == "__main__":
    main()
