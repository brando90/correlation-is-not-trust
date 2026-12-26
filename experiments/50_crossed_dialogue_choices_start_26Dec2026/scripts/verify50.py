"""Independent numerical replay of Experiment 50. No inference or analysis imports.

Run python3 scripts/verify50.py from the experiment directory. The JSON
contains only aggregate rates, costs, endpoint intervals and decisions.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import fmean

import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "results"
MANIFEST = "9fee3e4063e27ccb718045cb710564a7649036ff738c75682d4e1f46450fae52"
BLIND = "f717f5cda49835e3d35d8a2c0d96146405afe7eabea443bc36734a702cc3310c"
MODEL = ["Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28"]
SEED, DRAWS = 2026122651, 20_000
PRIMARY = {"expected_minus_margin":0., "length_vote_minus_margin":0.,
           "single_switch_minus_margin_instability":.10, "generated_switch_minus_repeat":.10}
PAIRS = tuple(f"{i:03b}" for i in range(8))
CELLS = (*PAIRS, "rep", "s1", "s2")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "Duplicate JSON field")
    return dict(pairs)


def index_records(rows, keys):
    expected = {(k, c) for k in keys for c in CELLS}
    data = {k:{} for k in keys}
    seen = set()
    for r in rows:
        k, c = r["key"], r["cell"]
        require((k,c) in expected, "Duplicate or unexpected request")
        expected.remove((k,c))
        require(type(r["n"]) is int and 1 <= r["n"] <= 3072, "Length")
        require(re.fullmatch("[0-9a-f]{64}", r["sha"]), "Request digest")
        if c != "rep":
            require(r["sha"] not in seen, "Unplanned duplicate input")
            seen.add(r["sha"])
        single = c.startswith("s")
        z, n, v = r["logits"], r["generated"], r["verdict"]
        require(isinstance(z,list) and len(z) == (5 if single else 2)
                and all(type(x) in (int,float) and math.isfinite(x) for x in z), "Logits")
        require(type(n) is int and ((n==0 and v is None) if single else
                (1 <= n <= 16 and v in (None,"A","B"))), "Generated decision")
        data[k][c] = r
    require(not expected, "Missing requests, withholding verdicts")
    for tab in data.values():
        require(all(tab["rep"][f] == tab["000"][f] for f in ("sha","n")), "Repeat input mismatch")
    return data


def read(root):
    manifest = (root/"manifest.json").read_bytes()
    require(digest(manifest)==MANIFEST, "Manifest changed")
    labels = (root/"labels.csv").read_bytes()
    hashes = json.loads(manifest,object_pairs_hook=unique)["hashes"]
    require(hashes["labels.csv"]==digest(labels) and hashes["blind.jsonl"]==BLIND, "Labels changed")
    rows = list(csv.DictReader(labels.decode().splitlines()))
    keys = [r["key"] for r in rows]
    require(len(rows)==len(set(keys))==800 and sorted(r["gold"] for r in rows)==["1"]*400+["2"]*400,
            "Unexpected sample")
    meta = json.loads((root/"qwen.meta.json").read_bytes(),object_pairs_hook=unique)
    raw = (root/"qwen.jsonl").read_bytes()
    require(meta["model"]==MODEL and meta["sha"]==digest(raw) and meta["blind"]==BLIND
            and meta["rows"]==8800 and 8800 <= meta["attempts"] <= 17600, "Log provenance")
    data = index_records((json.loads(line,object_pairs_hook=unique) for line in raw.splitlines()),keys)
    return rows, data, meta["sha"]


def expected_digit(logits):
    weights = [math.exp(x - max(logits)) for x in logits]
    return math.fsum(i*w for i,w in enumerate(weights)) / math.fsum(weights)


def choose(a, b):
    return 1 if a>b else 2 if b>a else None


def identity(code, letter):
    if letter is None:
        return None
    code = "000" if code=="rep" else code
    order = (1,2) if code[0]=="0" else (2,1)
    labels = ("A","B") if code[1]=="0" else ("B","A")
    return dict(zip(labels, order))[letter]


def mismatch(a, b):
    return (0.,1.) if a is None or b is None else (float(a!=b),)*2


def dialogue(row, tab):
    """Compute within-dialogue expectations by literally assigning A and B to answers."""
    gold = int(row["gold"])
    longer = choose(int(row["chars_1"]),int(row["chars_2"]))
    expected = choose(*(expected_digit(tab[s]["logits"]) for s in ("s1","s2")))
    def error(pick):
        return .5 if pick is None else float(pick != gold)
    hard, free, support = {}, {}, {}
    for c in (*PAIRS,"rep"):
        a,b = tab[c]["logits"]
        hard[c] = identity(c,"A" if a>=b else "B")
        free[c] = identity(c,tab[c]["verdict"])
        support[c] = {identity(c,"A"):a, identity(c,"B"):b}
    margin, vote = {}, {}
    for field in "01":
        for instruction in "01":
            cell = field+instruction
            first, reverse = "0"+cell, "1"+cell
            totals = [support[first][j]+support[reverse][j] for j in (1,2)]
            margin[cell] = choose(*totals)
            vote[cell] = hard[first] if hard[first]==hard[reverse] else longer
    edges = [(order+"0"+i, order+"1"+i) for order in "01" for i in "01"]
    swaps = [(margin["0"+i],margin["1"+i]) for i in "01"]
    strict = fmean(a!=b and None not in (a,b) for a,b in swaps)
    zero = fmean(None in pair for pair in swaps)
    switched = fmean(hard[a]!=hard[b] for a,b in edges)
    risk = fmean(map(error,margin.values()))
    fallback = fmean(map(error,vote.values()))
    points = dict(expected=error(expected), length_vote=fallback, margin=risk,
                  single=fmean(error(hard[c]) for c in PAIRS),
                  single_repeat=float(hard["000"]!=hard["rep"]), single_switch=switched,
                  strict_opposite=strict, either_sum_zero=zero, margin_instability=strict+zero,
                  expected_minus_margin=error(expected)-risk, length_vote_minus_margin=fallback-risk,
                  single_switch_minus_margin_instability=switched-strict-zero,
                  unknown_main=fmean(free[c] is None for c in PAIRS),
                  unknown_repeat=float(free["rep"] is None),
                  input_tokens_single=fmean(tab[c]["n"] for c in PAIRS),
                  input_tokens_margin_or_vote=2*fmean(tab[c]["n"] for c in PAIRS),
                  input_tokens_expected=tab["s1"]["n"]+tab["s2"]["n"])
    # Exploratory oracle and adversary. Choose a field assignment after seeing
    # the reference, separately per dialogue and instruction. Zero costs 1/2.
    for name, fn in (("best",min),("worst",max)):
        alt = fmean(fn(error(a),error(b)) for a,b in swaps)
        points["posthoc_"+name+"_field_error"] = alt
        points["posthoc_expected_minus_"+name+"_field"] = error(expected)-alt
        points["posthoc_length_vote_minus_"+name+"_field"] = fallback-alt
    bounds = {k:(v,v) for k,v in points.items()}
    label = np.mean([mismatch(free[a],free[b]) for a,b in edges],axis=0)
    repeat = mismatch(free["000"],free["rep"])
    bounds.update(generated_switch=label, generated_repeat=repeat,
                  generated_switch_minus_repeat=(label[0]-repeat[1],label[1]-repeat[0]))
    return bounds


def verdict(interval, threshold):
    if interval[0] > threshold:
        return "supported"
    if interval[1] < threshold:
        return "contradicted"
    return "unresolved"


def summarize(records, draws=DRAWS, seed=SEED):
    n = len(records)
    names = list(records[0])
    values = np.array([[r[k] for k in names] for r in records],float)
    require(np.all(values[:,:,0]<=values[:,:,1]), "Reversed bounds")
    rng = np.random.default_rng(seed)
    # One sample of complete dialogues for every statistic and both endpoints.
    samples = np.empty((draws,len(names),2))
    for start in range(0,draws,250):
        take = min(draws-start,250)
        indices = rng.integers(n,size=(take,n))
        counts = np.stack([np.bincount(ix,minlength=n) for ix in indices])
        samples[start:start+take] = (counts @ values.reshape(n,-1)).reshape(take,-1,2)/n
    results = {}
    for j,k in enumerate(names):
        def interval(tail):
            return [float(np.quantile(samples[:,j,0],tail)),float(np.quantile(samples[:,j,1],1-tail))]
        stat = dict(bounds=values[:,j].mean(0).tolist(), marginal95=interval(.025))
        if k in PRIMARY:
            stat["simultaneous95"] = interval(.025/4)
            stat["decision"] = verdict(stat["simultaneous95"],PRIMARY[k])
        results[k] = stat
    decisions = {results[k]["decision"] for k in list(PRIMARY)[:3]}
    joint = "contradicted" if "contradicted" in decisions else (
        "supported" if decisions=={"supported"} else "unresolved")
    return dict(dialogues=n,seed=seed,draws=draws,metrics=results,margin_claim=joint,
                generated_claim=results["generated_switch_minus_repeat"]["decision"])


def verify(root):
    rows, data, checksum = read(root)
    output = summarize([dialogue(r,data[r["key"]]) for r in rows])
    output.update(log_sha256=checksum, input_tokens=sum(r["n"] for t in data.values() for r in t.values()),
                  generated_tokens=sum(r["generated"] for t in data.values() for r in t.values()),
                  scope="Rates are fractions. Input costs per dialogue exclude controls. Posthoc field limits use the reference.")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    text = json.dumps(verify(args.root),indent=2,sort_keys=True,allow_nan=False)
    if args.out:
        args.out.write_text(text+"\n")
    else:
        print(text)
