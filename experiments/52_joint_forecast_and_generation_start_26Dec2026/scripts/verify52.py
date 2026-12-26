"""Independent Experiment 52 replay, primary endpoints only. No model calls.

Reconstruct the ordinal calibration with positive threshold gaps and numerical
derivatives. Keep development fits fixed in all paired test-prompt resamples.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

ROOT = Path(__file__).resolve().parents[1] / "results"
LABELS = "6f347c05d470af58e08d198bd9233c662e764d3f5017775be5eaf72bf6af2f1b"
BLIND = "f83186c97820778e5ec1392da27c7f720c019d5b6611367f6d89cbe1938c0560"
BUILDER = "abeefe5c60e04f9d663d6ade8ae631010b7b0e9a4f0f90f9624591d032112d0e"
COLLECTOR = "a82ec1111cdc1fc9ec0e0bda9a3ba72d48b68acf521ceffe9046d545b7a32db7"
INPUTS = "cacafc134b07a957a9dcfd736f186ee61dc92455593f16472eeec30b7188cb18"
MODEL = ["Qwen/Qwen2.5-7B-Instruct","a09a35458c702b33eeacc393d103063234e8bc28"]
CELLS = (*[f"{i:03b}" for i in range(8)],"rep")
SEED, DRAWS = 2026122652, 20000
PRIMARY = {"constant_minus_model_rps":0., "length_minus_model_rps":0., "generated_switch_minus_repeat":.1}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(items):
    require(len(dict(items)) == len(items), "Duplicate JSON field")
    return dict(items)


def journal(records, keys, test):
    expected = {(k,c) for k in keys for c in ("s1","s2")}
    expected.update((k,c) for k in test for c in CELLS)
    data, hashes = {k:{} for k in keys}, set()
    for row in records:
        k, c = row["key"], row["cell"]
        require((k,c) in expected, "Duplicate or unexpected request")
        expected.remove((k,c))
        require(type(row["n"]) is int and row["n"]>0 and re.fullmatch("[0-9a-f]{64}",row["sha"]),
                "Invalid input length or digest")
        if c != "rep":
            require(row["sha"] not in hashes, "Unplanned duplicate input")
            hashes.add(row["sha"])
        single = c in ("s1","s2")
        z, n, v = row["logits"], row["generated"], row["verdict"]
        require(isinstance(z,list) and len(z)==(5 if single else 2)
                and all(type(x) in (int,float) and math.isfinite(x) for x in z), "Invalid logits")
        require(type(n) is int and ((n==0 and v is None) if single else
                (1<=n<=16 and v in ("A","B",None))), "Malformed generation")
        data[k][c] = row
    require(not expected, "Missing requests, withholding verdict")
    for k in test:
        require(all(data[k]["000"][f]==data[k]["rep"][f] for f in ("sha","n")), "Changed repeat")
    return data


def plan_digest(data):
    requests = sorted((k,c,r["n"],r["sha"]) for k,cells in data.items() for c,r in cells.items())
    return digest(json.dumps(requests,separators=(",",":")).encode())


def read(root, labels):
    raw = labels.read_bytes()
    require(digest(raw)==LABELS, "Unexpected label panel")
    rows = list(csv.DictReader(raw.decode().splitlines()))
    keys = [r["key"] for r in rows]
    require(len(set(keys))==264 and [r["fold"] for r in rows]==["dev"]*64+["test"]*200, "Split")
    log = (root/"qwen.jsonl").read_bytes()
    meta = json.loads((root/"qwen.meta.json").read_bytes(),object_pairs_hook=unique)
    require(meta["model"]==MODEL and meta["sha"]==digest(log) and meta["rows"]==2328 and
            meta["blind"]==BLIND and meta["requests"]==BUILDER and meta["collector"]==COLLECTOR
            and 2328<=meta["attempts"]<=4656,
            "Panel or model mismatch")
    data = journal((json.loads(s,object_pairs_hook=unique) for s in log.splitlines()),keys,keys[64:])
    require(plan_digest(data)==INPUTS, "Tokenized inputs differ from frozen plan")
    def column(field):
        return np.array([int(row[field+"_"+j]) for row in rows for j in "12"])
    scores = np.array([np.argmax(data[k][c]["logits"]) for k in keys for c in ("s1","s2")])
    calls = [{c:data[k][c]["verdict"] for c in CELLS} for k in keys[64:]]
    return scores, column("chars"), column("helpfulness"), calls, meta["sha"]


def calibrated_cdf(dev_x, dev_y, test_x):
    """Fit penalized ordinal log loss. Penalize thresholds themselves, not the gaps."""
    mu, scale = np.mean(dev_x), np.std(dev_x) or 1.
    def cdf(p, x):
        return expit(np.cumsum(p[:3])-p[3]*((np.asarray(x)-mu)/scale)[:,None])
    def loss(p):
        dist = np.diff(cdf(p, dev_x), axis=1, prepend=0., append=1.)
        probabilities = dist[np.arange(len(dev_y)),dev_y]
        penalty = np.sum(np.cumsum(p[:3])**2)+p[3]**2
        return -np.log(np.maximum(probabilities,1e-15)).mean()+.01*penalty
    fit = minimize(loss, [-1.,1.,1.,0.], method="L-BFGS-B", jac="3-point",
                   bounds=[(None,None),(1e-6,None),(1e-6,None),(0,None)],
                   options={"ftol":1e-14,"gtol":1e-8,"maxiter":1000})
    require(fit.success, "Ordinal optimization failed")
    return cdf(fit.x,test_x)


def losses(scores, lengths, y, development=128):
    """One entry per test dialogue, averaging two responses and three thresholds."""
    require(len(scores)==len(lengths)==len(y) and np.isin(y,range(4)).all(), "Rating support")
    empirical = y[:,None] <= np.arange(3)
    def rps(pred):
        return np.square(pred-empirical[development:]).reshape(-1,6).mean(1)
    def forecast(x):
        return calibrated_cdf(x[:development],y[:development],x[development:])
    return rps(empirical[:development].mean(0)), rps(forecast(lengths)), rps(forecast(scores))


def switches(letters):
    """The same letter switches answers when only labels change. Repeats do the reverse."""
    comparisons = [("000","010"),("001","011"),("100","110"),("101","111")]
    known = [letters[a]==letters[b] for a,b in comparisons if None not in (letters[a], letters[b])]
    changed = sum(known)
    a, b = letters["000"], letters["rep"]
    if None in (a,b):
        repeat_lo, repeat_hi = 0., 1.
    else:
        repeat_lo = repeat_hi = float(a!=b)
    return changed/4-repeat_hi, (changed+4-len(known))/4-repeat_lo


def verdict(intervals):
    if all(intervals[k][0]>cut for k,cut in PRIMARY.items()):
        return "SUPPORTED"
    if any(intervals[k][1]<cut for k,cut in PRIMARY.items()):
        return "CONTRADICTED"
    return "UNRESOLVED"


def summarize(constant, length, model, calls, draws=DRAWS):
    n = len(calls)
    require(len(constant)==len(length)==len(model)==n, "Unpaired data")
    low, high = np.array([switches(row) for row in calls]).T
    indices = np.random.default_rng(SEED).integers(n,size=(draws,n))
    endpoints, intervals = {}, {}
    tail = .025 / 3
    for name, (a,b) in zip(PRIMARY, ((constant-model,)*2,(length-model,)*2,(low,high))):
        # Literal resampling independently of any matrix-of-multiplicities implementation.
        samples = a[indices].mean(1)
        upper = samples if a is b else b[indices].mean(1)
        intervals[name] = [float(np.quantile(samples,tail)),float(np.quantile(upper,1-tail))]
        endpoints[name] = dict(bounds=[float(a.mean()),float(b.mean())], simultaneous95=intervals[name])
    return dict(prompts=n, seed=SEED, draws=draws, primary=endpoints, verdict=verdict(intervals),
                rps=dict(constant=float(constant.mean()),length=float(length.mean()),model=float(model.mean())))


def verify(root, labels=None):
    if labels is None:
        labels, = root.parents[1].glob("44_*/results/labels.csv")
    scores, lengths, y, calls, checksum = read(root, labels)
    result = summarize(*losses(scores,lengths,y),calls)
    return dict(result, labels_sha256=LABELS, plan_sha256=INPUTS, log_sha256=checksum)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    parser.add_argument("--labels",type=Path)
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    blob = json.dumps(verify(args.root.resolve(),args.labels),sort_keys=True,indent=2,allow_nan=False)
    if args.out:
        args.out.write_text(blob+"\n")
    else:
        print(blob)
