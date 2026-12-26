"""Matched reanalysis. Run with python3 scripts/analyze.py from this folder."""
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import kendalltau, pearsonr, spearmanr

HERE = Path(__file__).resolve().parents[1]
EXPS = HERE.parent
OUT = HERE / "results"
sys.path.insert(0, str(next(EXPS.glob("27_*")) / "scripts"))
import analyze_exp27 as cal

SEED = 20261225
FRONT = ["astra_codex", "opus55_claude"]
MODELS = FRONT + ["gemma3_27b", "llama31_8b", "mistral7b_v03", "qwen25_7b"]
HASHES = {}


def source(num, name):
    path = next(EXPS.glob(f"{num}_*")) / "results" / name
    HASHES[str(path.relative_to(EXPS))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path


def rows(num, name):
    with source(num, name + ".csv").open(newline="") as f:
        return list(csv.DictReader(f))


def put(d, k, v):
    if k in d:
        raise ValueError(f"Duplicate {k}")
    d[k] = v


def pt(good, bad):
    return float(bad > good) + .5 * (bad == good)


def choices(data):
    sides = defaultdict(dict)
    for r in data:
        if int(r.get("valid", 1)) == 0:
            continue
        side = r["order"]
        assert side in ("good_first", "bad_first") and r["choice"] in ("A", "B")
        ok = int((side == "good_first") == (r["choice"] == "A"))
        if "preferred_side" in r:
            assert r["preferred_side"] == ("good" if ok else "bad")
        else:
            assert ok == int(r["picked_good"])
        put(sides[r["pair_id"]], side, 1 - ok)
    return {k: sum(v.values()) / 2 for k, v in sides.items() if len(v) == 2}


def weights(clusters):
    unique, group = np.unique(clusters, return_inverse=True)
    n = len(unique)
    freq = np.random.default_rng(SEED).multinomial(n, np.full(n, 1/n), size=10000)
    w = freq[:, group]
    return w / w.sum(axis=1, keepdims=True)


def ci(x, w):
    x = np.asarray(x, dtype=float)
    return [float(x.mean()), *np.quantile(w @ x, [.025, .975]).tolist()]


def compare(old, new, universe, tasks=None):
    assert old.keys() <= universe and new.keys() <= universe
    keys = sorted(old.keys() & new.keys())
    groups = [tasks[k] if tasks else k for k in keys]
    w = weights(groups)
    x, y = (np.array([arm[k] for k in keys]) for arm in (old, new))
    out = dict(total=len(universe), matched=len(keys), clusters=len(set(groups)),
               missing_old=sorted(universe - old.keys()), missing_new=sorted(universe - new.keys()),
               old_minus_new=ci(x-y, w))
    for label, a in (("old", x), ("new", y)):
        out[label] = dict(loss=ci(a, w), strict=ci(a == 1, w), ties_or_flips=ci(a == .5, w),
                          strict_n=int(sum(a == 1)), half_n=int(sum(a == .5)),
                          coverage=ci(a != .5, w), selective_risk=float(np.mean(a[a != .5])))
    out["full_bounds"] = [float(np.mean([old.get(k, b)-new.get(k, 1-b)
                                         for k in sorted(universe)])) for b in (0, 1)]
    return out


def lean(m):
    data = rows(22, f"scores_{m}_unnamed_entail")
    ref, bug, task = {}, {}, {}
    for r in data:
        s = int(r["score_0_5"])
        assert 0 <= s <= 5
        if r["kind"] == "ID1":
            put(ref, r["task"], s)
        if r["kind"] == "BUG":
            key = r["task"] + "__" + r["probe_id"]
            put(bug, key, s)
            task[key] = r["task"]
    assert len(bug) == 37
    pairs = rows(33, f"choices_{m}_33b_lean_bug_gate")
    assert all(task[r["pair_id"]] == r["cluster"] for r in pairs)
    old = {k: pt(ref[task[k]], v) for k, v in bug.items()}
    result = compare(old, choices(pairs), set(bug), task)
    result["reference_ceiling"] = sum(ref[task[k]]==5 for k in old)
    # Retain the observed order even when its counterpart is missing.
    valid = [r for r in pairs if int(r.get("valid", 1))]
    wrong = sum((r["order"] == "good_first") != (r["choice"] == "A") for r in valid)
    missing = 2*len(old)-len(valid)
    result["missing_orders"] = missing
    result["order_bounds"] = [float(np.mean(list(old.values())))-(wrong+extra)/(2*len(old))
                              for extra in (missing,0)]
    return result


def scores(data, natural):
    out = defaultdict(dict)
    for r in data:
        if r.get("probe_kind", "NAT_R1") != ("NAT_R1" if natural else "ORIG_1"):
            continue
        if not natural and r["split"] != "test":
            continue
        key = r["pair_id"] if natural else r["item_id"]
        x, y = int(r["score_0_4"]), int(r["human_correctness"])
        assert 0 <= x <= 4 and 0 <= y <= 4
        side = r["side"] if natural else "original"
        if natural:
            assert (side == "good" and y == 4) or (side == "bad" and y <= 1)
        put(out[key], side, (x, y))
    return {k: [v[s] for s in sorted(v)] for k, v in out.items() if len(v) == (2 if natural else 1)}


def fit(data):
    train = [r for r in data if r["split"] == "train"]
    assert len(train) == len({r["item_id"] for r in train}) == 100
    x, y = (np.array([int(r[k]) for r in train]) for k in ("score_0_4", "human_correctness"))
    return cal.fit_ce_ordinal(x.astype(float), y)


def vectors(data, keys, model):
    x, y = np.array([data[k] for k in keys]).reshape(-1, 2).T
    p = cal.ordinal_probs(x, *model)
    assert np.allclose(p.sum(axis=1), 1)
    metrics = [fn(p, y).reshape(len(keys), -1).mean(axis=1)
               for fn in (cal.item_rps, cal.item_ce, cal.item_tvd)]
    return x, y, np.array(metrics)


def calibration(a, b, fits, universe=None):
    keys = sorted(a.keys() & b.keys())
    w = weights(keys)
    if universe is None:
        universe = a.keys() | b.keys()
    assert a.keys() | b.keys() <= universe
    out = dict(n=len(keys), missing_batched=sorted(universe-a.keys()),
               missing_isolated=sorted(universe-b.keys()))
    vals = []
    for label, arm, model in zip(["batched", "isolated"], (a, b), fits):
        x, y, v = vectors(arm, keys, model)
        if vals:
            assert np.array_equal(y0, y)
        y0 = y
        vals.append(v)
        out[label] = dict(rps=ci(v[0], w), ce=ci(v[1], w), tvd=ci(v[2], w),
                          pearson=float(pearsonr(x,y).statistic), spearman=float(spearmanr(x,y).statistic),
                          kendall=float(kendalltau(x,y).statistic), raw_mean=float(x.mean()),
                          human_mean=float(y.mean()), mae=float(abs(x-y).mean()), bias=float((x-y).mean()))
    for name, delta in zip(("rps", "ce", "tvd"), vals[1]-vals[0]):
        out[name+"_isolated_minus_batched"] = ci(delta, w)
    return out


def selection(panel):
    keys = sorted(set.intersection(*(set(v[0]) for v in panel.values())))
    ids = sorted(panel)
    vec = [vectors(panel[m][0], keys, panel[m][1]) for m in ids]
    assert all(np.array_equal(v[1], vec[0][1]) for v in vec)
    xs = np.stack([v[0].reshape(-1, 2) for v in vec])
    y = vec[0][1].reshape(-1, 2)
    rps = np.stack([v[2][0] for v in vec])
    loss = (xs[:,:,0] > xs[:,:,1]) + .5*(xs[:,:,0] == xs[:,:,1])  # bad, good
    rng = np.random.default_rng(SEED)
    runs = []
    for i in range(200):
        perm = rng.permutation(len(keys))
        pick, test = np.split(perm, [len(keys)//2])
        assert set(pick).isdisjoint(test)
        rank = [spearmanr(x[pick].ravel(), y[pick].ravel()).statistic for x in xs]
        assert np.isfinite(rank).all()
        r, l = rps[:,pick].mean(axis=1), loss[:,pick].mean(axis=1)
        idx = [r.argmin(), np.argmax(rank), l.argmin(), np.where(r <= r.min()+.01, l, np.inf).argmin()]
        runs.append([(ids[j], float(loss[j,test].mean())) for j in idx])
    out = dict(n=len(keys), selection=len(pick), evaluation=len(test), splits=len(runs))
    for j, name in enumerate(["RPS", "Spearman", "loss", "within_margin"]):
        diff = np.array([run[j][1]-run[0][1] for run in runs])
        out[name] = dict(picks=dict(Counter(run[j][0] for run in runs)),
                         loss=float(np.mean([run[j][1] for run in runs])),
                         minus_RPS=[float(diff.mean()), *np.quantile(diff, [.025,.975]).tolist()])
    return out


def main():
    OUT.mkdir(exist_ok=True)
    audit = json.loads(source(32, "adjudication_exp32c.json").read_text())
    excluded = {p["pair_id"] for p in audit["pairs"] if p["category"] in
                ("human_label_error_H2", "ambiguous_tie")}
    assert len(excluded) == 8
    result = dict(lean={m: lean(m) for m in FRONT}, natural={}, original={}, checklist={}, sensitivity={})
    # One Opus prompt is absent from every Opus file. Use a shared manifest.
    universe = {r["pair_id"] for m in MODELS
                for r in rows(33, f"scores_{m}_33a_bs1_nat")}
    panel, isolated_panel = {}, {}
    for m in MODELS:
        if m in FRONT:
            train = rows(27, f"scores_{m}_exp27")
            fits = [fit(train)]*2
            batched = rows(32, f"scores_{m}_exp32a_pt")
            base = rows(31, f"choices_{m}_exp31a_pw")
        else:
            a = rows(32, f"scores_{m}_exp27_vllm")
            b = rows(33, f"scores_{m}_33a_bs1_e27")
            fits = [fit(a), fit(b)]
            result["original"][m] = calibration(scores(a, False), scores(b, False), fits)
            batched = rows(32, f"scores_{m}_exp32_pt_vllm")
            base = rows(32, f"choices_{m}_exp32_pw_vllm")
        isolated = rows(33, f"scores_{m}_33a_bs1_nat")
        aa, bb = scores(batched, True), scores(isolated, True)
        panel[m] = (aa, fits[0])
        isolated_panel[m] = (bb, fits[1])
        result["natural"][m] = calibration(aa, bb, fits, universe)
        result["natural"][m]["posthoc_same_fit_change"] = calibration(
            aa, bb, [fits[0]]*2, universe)["rps_isolated_minus_batched"]
        dcj = rows(33, f"choices_{m}_33a_dcj_pw_nat")
        assert all(r["pair_id"] in universe for r in base + dcj + isolated + batched)
        assert len(universe) == 87 and excluded <= universe
        old, new = choices(base), choices(dcj)
        result["checklist"][m] = compare(old, new, universe)
        restricted = [{k:v for k,v in arm.items() if k not in excluded} for arm in [old,new]]
        result["sensitivity"][m] = compare(*restricted, universe-excluded)
    result["selection"] = selection(panel)
    result["posthoc_isolated_selection"] = selection(isolated_panel)
    result["sha256"] = HASHES
    (OUT/"matched.json").write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")
    for g in ("lean","checklist","sensitivity"):
        for m, v in result[g].items():
            print(g, m, v["matched"], v["clusters"], *(round(v[a]["loss"][0],4) for a in ["old","new"]),
                  np.round(v["old_minus_new"],4), np.round(v["full_bounds"],4))
    for g in ("natural","original"):
        for m,v in result[g].items():
            print(g,m,v["n"],np.round(v["rps_isolated_minus_batched"],5))
    print(result["selection"])


if __name__ == "__main__":
    main()
