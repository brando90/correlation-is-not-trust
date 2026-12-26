"""Post hoc Experiment 45 sensitivity. Randomize equally on ties outside the uniform budget."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

SEED, DRAWS = 2026122652, 20000
PANEL_SHA = "050476162e73e9d30e0c102a0179f8f560a488e1d356905662c122cb1e75be99"
MODELS = ("gemma3_27b", "llama31_8b", "mistral7b_v03", "qwen25_7b")
ROOT = Path(__file__).resolve().parents[1] / "results"


def load(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != PANEL_SHA:
        raise ValueError("Unexpected Experiment 45 panel")
    records = list(csv.DictReader(path.read_text().splitlines()))
    index = {(r["pair_id"], r["model"]): r for r in records}
    ids = sorted({k for k, _ in index})
    if len(index) != len(records) or len(index) != 4 * len(ids) or len(ids) != 87:
        raise ValueError("Unexpected pair IDs or duplicate rows")
    def matrix(field):
        return np.array([[int(index[k,m][field]) for m in MODELS] for k in ids])
    arrays = {field: matrix(field) for field in records[0] if field not in ("model", "pair_id")}
    for field in ("votes_lo", "votes_hi", "votes_tie", "chars_lo", "chars_hi"):
        if not np.all(arrays[field] == arrays[field][:,:1]):
            raise ValueError("Mismatched human data across models")
    votes = arrays["votes_lo"] + arrays["votes_hi"] + arrays["votes_tie"]
    keep = votes[:,0] > 0
    if keep.sum() != 86 or votes[:,0].sum() != 325:
        raise ValueError("Unexpected number of matching votes")
    return {name: x[keep] for name, x in arrays.items()}


def policies(x, arm, counts):
    """Rows of counts give prompt multiplicities. Each column of the result is a fixed judge."""
    n = len(x["votes_hi"])
    vote_n = x["votes_lo"] + x["votes_hi"] + x["votes_tie"]
    lower = (x["votes_lo"] + x["votes_tie"] / 2) / vote_n
    def loss(pick_lo):
        return lower * (1 - pick_lo) + (1 - lower) * pick_lo
    def average(values):
        return counts @ values / n
    difference = x["score_lo"] - x["score_hi"]
    tie = (difference == 0).astype(float)
    longer = loss((1 + np.sign(x["chars_lo"] - x["chars_hi"])) / 2)
    scores = loss((1 + np.sign(difference)) / 2)
    direct = (loss(x[arm+"_hi_first"]) + loss(x[arm+"_lo_first"])) / 2
    k = average(tie)
    S, C = average(scores), average(direct)
    F = average(np.where(tie, longer, scores))
    T = average(np.where(tie, direct, scores))
    # Integrate over all k-subsets separately for every resampled judge.
    U_S = (1 - k) * S + k * C
    U_F = (1 - k) * F + k * C
    if np.any(k == 0):
        raise ValueError("Conditional length error undefined in a resample with no ties")
    return dict(S=S, F=F, C=C, T=T, U_S=U_S, U_F=U_F, U_S_minus_T=U_S-T,
                U_F_minus_T=U_F-T, F_minus_S=F-S, U_F_minus_U_S=U_F-U_S,
                S_minus_T=S-T, tie_fraction=k, length_error_on_ties=average(tie*longer)/k)


def interval(x):
    return [float(x[0]), *np.quantile(x[1:], [.025, .975]).tolist()]


def analyze(path):
    x = load(path)
    n = len(x["votes_hi"])
    draws = np.random.default_rng(SEED).integers(n, size=(DRAWS, n))
    counts = np.vstack([np.ones(n)] + [np.bincount(inds, minlength=n) for inds in draws])
    out = dict(seed=SEED, draws=DRAWS, prompts=n, votes=325, panel_sha256=PANEL_SHA,
               scope="Post hoc. Estimate and marginal 95% paired prompt interval. Positive U_S minus T favors T.",
               grouping="Average within prompt over votes, then across prompts, then equally over fixed judges.",
               tie_counts=dict(zip(MODELS, (x["score_lo"]==x["score_hi"]).sum(0).tolist())),
               longer_hi=int((x["chars_hi"][:,0]>x["chars_lo"][:,0]).sum()),
               longer_lo=int((x["chars_hi"][:,0]<x["chars_lo"][:,0]).sum()))
    for arm in ("ordinary", "structured"):
        stats = policies(x, arm, counts)
        out[arm] = {tag: {k: interval(m[:, j]) for k,m in stats.items()} for j,tag in enumerate(MODELS)}
        out[arm]["panel"] = {k: interval(m.mean(1)) for k,m in stats.items()}
        w = stats["tie_fraction"]
        out[arm]["pooled_length_error_on_ties"] = interval((w * stats["length_error_on_ties"]).sum(1)/w.sum(1))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", type=Path, default=ROOT / "panel45.csv")
    parser.add_argument("--out", type=Path, default=ROOT / "audit45.json")
    args = parser.parse_args()
    result = analyze(args.panel)
    args.out.write_text(json.dumps(result, allow_nan=False, indent=2, sort_keys=True) + "\n")
    print("45 ordinary U_S minus T", result["ordinary"]["panel"]["U_S_minus_T"])
