"""Post hoc 44/47/48 readout audit. Reconstruct planned batches from request order.

The journals record inputs and decisions, not kernel launches, attention weights
or generated strings. Planned shapes assume uninterrupted collection as sorted.
Comparisons across shapes are observational. No model weights are required.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.special import softmax

SEED, DRAWS = 2026122652, 20000
CHOICES = tuple(f"{i:03b}" for i in range(8))
MODELS = ("qwen", "phi", "smol")
PINS = {44: "6f347c05d470af58e08d198bd9233c662e764d3f5017775be5eaf72bf6af2f1b",
        48: "3cbc6ed2aeee4bfda0d4ef3cb0c4b7874dcf710489b7611d8d2c32e200286153"}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def shapes(log, budget):
    """Infer (rows, padded input width), separating requests from the same prompt."""
    plan, start, seen = [], 0, set()
    for i, r in enumerate(log):
        if r["key"] in seen or i - start == 16 or (i > start and (i - start + 1)*r["n"] > budget):
            plan.extend([(i - start, log[i-1]["n"])] * (i - start))
            start, seen = i, set()
        seen.add(r["key"])
    plan.extend([(len(log) - start, log[-1]["n"])] * (len(log) - start))
    return plan


def journal(root, num, tag, labels):
    path = root / "results"
    raw = (path / f"{tag}.jsonl").read_bytes()
    meta = json.loads((path / f"{tag}.meta.json").read_bytes())
    rows = list(map(json.loads, raw.splitlines()))
    require(sha(raw) == meta["sha"] and meta["rows"] == meta["attempts"] == len(rows), "Log or attempts")
    require(meta["collector"] == sha((root / "scripts" / f"collect{num}.py").read_bytes()), "Collector changed")
    hashes = [sha(json.dumps({k:r[k] for k in ("key","cell","n","sha")}).encode()) for r in rows]
    order = [(r["n"], h) for r,h in zip(rows,hashes)]
    require(order == sorted(order), "Unexpected collector order")
    plan = shapes(rows, 6144 if num == 47 else 8192)
    cells = ("000", "010", "100", "rep") if num == 48 else (*CHOICES, "rep")
    expected = {(r["key"],c) for r in labels if r.get("fold") != "dev" for c in cells}
    if num != 47:
        expected.update((r["key"],c) for r in labels for c in ("s1","s2"))
    table = {(r["key"], r["cell"]):dict(r,shape=shape) for r,shape in zip(rows,plan)}
    require(len(table)==len(rows) and table.keys()==expected, "Incomplete or duplicate cells")
    for k, c in table:
        if c == "rep":
            require(all(table[k,c][f] == table[k,"000"][f] for f in ("n","sha")), "Repeat changed")
    return table, meta["sha"]


def repeat_stats(tab, keys, generated):
    a, b = [[tab[k, c] for k in keys] for c in ("000", "rep")]
    same = np.array([x["shape"] == y["shape"] for x,y in zip(a,b)])
    same_n = np.array([x["shape"][0] == y["shape"][0] for x,y in zip(a,b)])
    if generated:
        initial, repeat = [np.array([row["decision"] for row in rows]) for rows in (a,b)]
        readable = (initial != "?") & (repeat != "?")
    else:
        initial, repeat = [np.array([row["logits"] for row in rows]) for rows in (a,b)]
        delta = repeat - initial
        readable = np.ones(len(keys), bool)
        initial, repeat = initial.argmax(1), repeat.argmax(1)
    def summary(mask):
        known = mask & readable
        result = dict(total=int(mask.sum()), both_readable=int(known.sum()),
                      switches=int((known & (initial != repeat)).sum()))
        if not generated and mask.any():
            result.update(any_logit_change=int((delta[mask]!=0).any(1).sum()),
                          max_logit_change=float(abs(delta[mask]).max()),
                          max_margin_change=float(abs(delta[mask,1] - delta[mask,0]).max()))
        return result
    return dict(same_batch_size=summary(same_n), different_batch_size=summary(~same_n),
                same_shape=summary(same), size_only_matches=summary(same_n & ~same))


def label_stats(tab, keys, num, counts):
    """Field-only changes on equal planned dimensions. Keep all edges from a prompt together."""
    edges = [("000","010")]
    if num == 44:
        edges += [("001","011"), ("100","110"), ("101","111")]
    sides = [(tab[k,a], tab[k,b]) for k in keys for a,b in edges]
    # Since only the fields swap, the same literal letter selects a different answer.
    switch = np.array([np.argmax(x["logits"]) == np.argmax(y["logits"]) for x,y in sides])
    same_size = np.array([x["shape"][0] == y["shape"][0] for x,y in sides])
    same = np.array([x["shape"] == y["shape"] for x,y in sides])
    def rate(mask):
        numerator = (mask & switch).reshape(len(keys),-1).sum(1)
        denominator = mask.reshape(len(keys),-1).sum(1)
        result = dict(switches=int(numerator.sum()), edges=int(denominator.sum()),
                      distinct_prompts=int((denominator>0).sum()))
        denom = counts @ denominator
        if denom.min() > 0:
            sampled = (counts @ numerator) / denom
            result["rate"] = [float(numerator.sum()/denominator.sum()), *np.quantile(sampled,[.025,.975]).tolist()]
        return result
    return dict(all=rate(np.ones(len(sides),bool)), same_batch_size=rate(same_size), same_shape=rate(same),
                different_batch_size=rate(~same_size))


def interfaces(x, y, keys):
    """Only the eight main cells. Parsed free-text letters may use multiple tokens."""
    cells = [(k,c) for k in keys for c in CHOICES]
    require(all(x[key][f]==y[key][f] for key in y for f in ("n","sha")), "Input mismatch")
    parsed = [key for key in cells if y[key]["decision"] != "?"]
    def changes(src, dest):
        changed = [k for k in parsed if "AB"[np.argmax(x[k]["logits"])]==src and y[k]["decision"]==dest]
        return dict(count=len(changed), prompts=len({k[0] for k in changed}),
                    min_margin=min((x[k]["logits"][1]-x[k]["logits"][0] for k in changed),default=None),
                    abs_margin_ge_1_5=sum(abs(x[k]["logits"][1]-x[k]["logits"][0])>=1.5 for k in changed))
    return dict(cells=len(cells), parsed=len(parsed), failures=len(cells)-len(parsed),
                a_to_b=changes("A","B"), b_to_a=changes("B","A"))


def metrics(tab, rows, num):
    keys = [r["key"] for r in rows]
    truth = np.array([int(r["gold"])==2 if num==48 else int(r["preference_strength"])>0 for r in rows])
    def pair(c):
        return np.array([tab[k,c]["logits"] for k in keys])
    def error(delta):
        return np.where(delta==0,.5,(delta>0)!=truth)
    def answer2(c):
        names = "AB" if c[1]=="0" else "BA"
        order = "12" if c[0]=="0" else "21"
        label = "AB".index(names[order.index("2")])
        return pair(c).argmax(1)==label
    digit = np.stack([pair("s1"), pair("s2")],axis=1)
    modal = digit.argmax(2)
    length_delta = np.array([int(r["chars_2"])-int(r["chars_1"]) for r in rows])
    error000 = (answer2("000")!=truth).astype(float)
    error010 = (answer2("010")!=truth).astype(float)
    stats = dict(error_000=error000, error_010=error010, error_010_minus_000=error010-error000,
                 longer=error(length_delta), tie=(modal[:,0]==modal[:,1]),
                 modal=error(modal[:,1]-modal[:,0]))
    if num == 44:
        errors = np.column_stack([answer2(c)!=truth for c in CHOICES])
        stats["direct"] = errors.mean(1)
        stats["direct_minus_longer"] = stats["direct"]-stats["longer"]
        stats["mismatch_minus_match"] = errors[:,[1,2,5,6]].mean(1)-errors[:,[0,3,4,7]].mean(1)
        stats["joint_relabel_and_instruction_switch"] = np.mean(
            [answer2(c)!=answer2(d) for c,d in (("000","011"),("100","111"))],axis=0)
    else:
        expected = softmax(digit,axis=2) @ np.arange(5)
        stats["expected_digit"] = error(expected[:,1]-expected[:,0])
        stats["margin"] = error(np.diff(pair("000"),axis=1)[:,0]-np.diff(pair("100"),axis=1)[:,0])
        stats["margin_minus_expected_digit"] = stats["margin"]-stats["expected_digit"]
    return stats, np.bincount(modal.ravel(),minlength=5).tolist()


def summarize(results, counts):
    n = counts.shape[1]
    out = {}
    for name in (*MODELS,"panel"):
        source = results[name] if name != "panel" else {
            k:np.mean([results[t][k] for t in MODELS],0) for k in results[MODELS[0]]}
        values = np.column_stack(list(source.values()))
        draws = counts @ values / n
        report = np.vstack([values.mean(0),np.quantile(draws,[.025,.975],axis=0)])
        out[name] = dict(zip(source,report.T.tolist()))
    return out


def analyze(experiments):
    roots = {}
    for n in (44,47,48):
        roots[n], = experiments.glob(f"{n}_*")
    out = dict(seed=SEED, draws=DRAWS, units="proportion, marginal 95% paired prompt bounds",
               scope="Exploratory. Shapes inferred from collector plan, assuming no unrecorded restart. No causal inference.",
               logs={}, repeats={}, labels_by_shape={}, interfaces={}, digit_counts={}, metrics={})
    for n in (44,48):
        raw = (roots[n] / "results" / "labels.csv").read_bytes()
        require(sha(raw) == PINS[n], "Label panel changed")
        labels = list(csv.DictReader(raw.decode().splitlines()))
        test = [r for r in labels if r.get("fold") != "dev"]
        keys = [r["key"] for r in test]
        stats = {}
        n_test = len(keys)
        indices = np.random.default_rng(SEED).integers(n_test, size=(DRAWS,n_test))
        counts = np.stack([np.bincount(x,minlength=n_test) for x in indices]).astype(float)
        del indices
        for tag in MODELS:
            name = f"{n}_{tag}"
            x, out["logs"][name] = journal(roots[n], n, tag, labels)
            out["repeats"][name] = repeat_stats(x,keys,False)
            out["labels_by_shape"][name] = label_stats(x,keys,n,counts)
            stats[tag], out["digit_counts"][name] = metrics(x,test,n)
            if n == 44:
                y, out["logs"]["47_"+tag] = journal(roots[47],47,tag,labels)
                out["repeats"]["47_"+tag] = repeat_stats(y,keys,True)
                out["interfaces"][tag] = interfaces(x,y,keys)
        out["metrics"][str(n)] = summarize(stats,counts)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiments",type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out",type=Path,default=Path(__file__).resolve().parents[1]/"results"/"batch_checks.json")
    args = parser.parse_args()
    result = analyze(args.experiments)
    args.out.write_text(json.dumps(result,allow_nan=False,indent=2,sort_keys=True)+"\n")
    print("Post hoc batch and decision diagnostics", args.out)
