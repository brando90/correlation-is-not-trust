#!/usr/bin/env python3
"""Replay Experiment 22B from score CSVs only. Run from the root or experiments/22_*/scripts."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
SCRIPTS = HERE if (HERE / "analyze_exp22.py").is_file() else next(
    Path.cwd().glob("experiments/22_*/scripts"))
sys.path.insert(0, str(SCRIPTS))
import analyze_exp22 as a

B, SEED = 2000, 20261223
OFFSETS = dict(V_bug=50, V_rn=51, V_rep_crit=52, V_ord=53, V_verb_crit=54,
               V_ord_minus_rep=55, V_verb_minus_rep=56)
FIELDS = "batch_id slot probe_id kind task item level score_0_5".split()


def load(path):
    with path.open(newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Wrong columns")
        rows = list(reader)
    if any(None in r or r["score_0_5"] not in list("012345") for r in rows):
        raise ValueError("Malformed scores")
    if len({(r["batch_id"], r["slot"]) for r in rows}) != len(rows):
        raise ValueError("Duplicate batch slot")
    return rows


def outcomes(rows):
    """Independent joins by task and probe for BUG/RN, by task and item for CRIT."""
    ref, criteria = {}, {}
    out = {k: {} for k in OFFSETS}
    for r in rows:
        t, kind, score = r["task"], r["kind"], int(r["score_0_5"])
        if kind == "ID1":
            ref[t] = score
        if kind in {"CRIT_HO", "VERB_CRIT"}:
            phase = r["batch_id"].rsplit("_", 1)[0]
            criteria.setdefault((t, r["item"]), {})[phase] = score
    for r in rows:
        t, kind, score = r["task"], r["kind"], int(r["score_0_5"])
        if t in ref and kind in {"BUG", "RN_b", "RN_d"}:
            key = (t, r["probe_id"])
            if kind == "BUG":
                out["V_bug"][key] = int(score >= ref[t])
            else:
                out["V_rn"][key] = int(score != ref[t])
    for key, q in criteria.items():
        if "CRIT_R1" not in q:
            continue
        for phase, k in [("CRIT_R2", "V_rep_crit"), ("CRIT_ORD", "V_ord"), ("VERB_CRIT", "V_verb_crit")]:
            if phase in q:
                out[k][key] = int(q[phase] != q["CRIT_R1"])
        for target, k in [("V_ord_minus_rep", "V_ord"), ("V_verb_minus_rep", "V_verb_crit")]:
            if key in out[k] and key in out["V_rep_crit"]:
                out[target][key] = out[k][key] - out["V_rep_crit"][key]
    return {k: v for k, v in out.items() if v}


def interval(values, seed):
    """Resample task totals and denominators, retaining all observations in each task."""
    tasks, ids = np.unique([t for t, _ in values], return_inverse=True)
    y = np.array(list(values.values()), dtype=int)
    totals, counts = np.bincount(ids, weights=y), np.bincount(ids)
    draws = np.random.default_rng(seed).integers(len(tasks), size=(B, len(tasks)))
    rates = totals[draws].sum(axis=1) / counts[draws].sum(axis=1)
    lo, hi = np.quantile(rates, [0.025, 0.975])
    return dict(n=len(y), n_tasks=len(tasks), value=float(y.mean()), ci_lo=float(lo),
                ci_hi=float(hi), finite_draws=B)


def validate(arm, pb, records):
    if set(records) != (set(pb) & set(OFFSETS)):
        raise ValueError(f"{arm} metric presence mismatch")
    for name, values in records.items():
        if interval(values, SEED + OFFSETS[name]) != pb[name]:
            raise ValueError(f"{arm} {name} count, point or interval mismatch")


def h1_comparison(arm, current):
    """Descriptive matched differences. These additional CIs do not affect the decision."""
    folder = a.EXP11_RES if arm == "qwen36_27b" else a.EXP10_RES
    baseline = outcomes(load(folder / f"scores_{arm}.csv"))
    result = {}
    for name in ("V_bug", "V_rn", "V_ord", "V_verb_crit", "V_rep_crit"):
        h = baseline[name]
        row = dict(h1_full_sum=sum(h.values()), h1_full=interval(h, 20261128))
        if name in current:
            e = current[name]
            keys = sorted(e.keys() & h.keys())
            row.update(entail_matched_sum=sum(e[k] for k in keys), h1_matched_sum=sum(h[k] for k in keys),
                       matched_entail_minus_h1=interval({k: e[k]-h[k] for k in keys}, SEED+OFFSETS[name]))
        result[name] = row
    return result


def status(results):
    previous = a.B, a.OUT
    try:
        a.B, a.OUT = B, Path(results)
        return _collect()
    finally:
        a.B, a.OUT = previous


def _collect():
    if a.SEED != SEED:
        raise ValueError("Unexpected analysis seed")
    models, details = {}, {}
    for arm, _ in a.MODELS:
        path = a.OUT / f"scores_{arm}_unnamed_entail.csv"
        extra = path.with_name(path.stem + "_completion.csv")
        if not path.exists():
            if extra.exists():
                raise ValueError("Recovery CSV without historical file")
            continue
        old, new = load(path), load(extra) if extra.exists() else []
        def recover(r):
            return r["batch_id"].startswith(("UNNAMED_RN_", "CRIT_ORD"))
        if len(old) != 196 or any(map(recover, old)) or not all(map(recover, new)):
            raise ValueError("Historical and recovered rows must remain separate")
        pb = a.analyze_part_b(arm)
        values = outcomes(old + new)
        validate(arm, pb, values)
        if pb["complete"] != (len(new) == 83):
            raise ValueError("Unexpected completeness")
        models[arm] = pb
        details[arm] = dict(batches=len({r["batch_id"] for r in old + new}),
                            recovered_rows=len(new), signed_sums={k: sum(v.values()) for k, v in values.items()},
                            sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                                    for p in (path, extra) if p.exists()},
                            descriptive_h1=h1_comparison(arm, values))
    return dict(seed=SEED, B=B, part_b_unnamed_transfer=models, audit=details,
                verdicts=dict(H22B_completed_models=sum(x["complete"] for x in models.values()),
                              H22B_unnamed_transfer_fails=a.part_b_verdict(models)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=a.OUT)
    print(json.dumps(status(parser.parse_args().results), indent=2, allow_nan=False))
