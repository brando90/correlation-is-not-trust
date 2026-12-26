"""Independent per-order reconstruction without using the analysis joins."""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]


def table(n, name):
    with (next(ROOT.glob(str(n)+"_*"))/"results"/(name+".csv")).open() as f:
        return list(csv.DictReader(f))


def test_every_order():
    saved = json.loads((Path(__file__).resolve().parents[1]/"results"/"transfer.json").read_text())
    for group, allowed, size in [("BUG",{"BUG"},37), ("CORE",{"WEAK","OVERC","VAC"},132)]:
        stats = saved[group]["stats"]
        panel = []
        for m in sorted(set(stats)-{"panel"}):
            early = m.startswith(("qwen36","qwen3_coder"))
            scores = table(11 if early else 15,"scores_"+m+("" if early else "_k3"))
            pts = {r["probe_id"]:float(r["score_0_5"]) for r in scores if r["score_0_5"]}
            orders = []
            for r in table(19,"choices_"+m):
                if r["set"] != "lean" or r["kind"] not in allowed:
                    continue
                margin = pts["ID1__"+r["cluster"]+"__0"]-pts[r["pair_id"][6:]]
                wrong = int(r["choice"] == ("B" if r["order"]=="good_first" else "A"))
                orders.append([.5-.5*np.sign(margin),wrong if margin==0 else int(margin<0),
                               wrong,int(margin==0)])
            assert len(orders)==size*2
            panel.extend(orders)
            check(orders,stats[m])
        assert len(panel)==size*12
        check(panel,stats["panel"])


def check(v,s):
    p,r,a,c = np.sum(v,axis=0)
    np.testing.assert_allclose([s[k][0] for k in ("point","routed","always","gain","routed_minus_always")],
                               np.array([p,r,a,p-r,r-a])/len(v))
    assert c == s["calls"] and len(v)==s["possible_calls"]
