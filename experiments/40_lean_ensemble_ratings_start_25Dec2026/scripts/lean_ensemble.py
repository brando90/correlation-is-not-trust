#!/usr/bin/env python3
"""Experiment 40. Paired rating losses for the Lean ensembles in 28A."""

import argparse
import csv
import hashlib
import importlib.util
import json
import platform
from pathlib import Path

import numpy as np
import scipy
from scipy.stats import rankdata

SEED, DRAWS = 2026122540, 10_000
ITEMS = Path("/lfs/skampere1/0/brando9/veribench_e39/experiments/"
             "100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl")
PIN = "ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c"
JUDGES = {"astra": "astra_codex", "opus": "opus55_claude"}
KINDS = {"CRIT_TR": "CRIT_TR", "CRIT_R1": "CRIT_HO"}


def load_calibration(path):
    spec = importlib.util.spec_from_file_location("exp07", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if mod.ITEMS_SHA256_EXPECTED != PIN:
        raise ValueError("Exp 07 pin changed")
    mod.ITEMS_JSONL = ITEMS
    return mod


def check_items(items):
    by_item = {r["item"]: r for r in items}
    if len(items) != 75 or len(by_item) != 75:
        raise ValueError("Expected 75 unique criterion items")
    for r in items:
        ratings = r["all5_ratings"]
        if len(ratings) not in (4, 5) or any(v not in range(6) for v in ratings):
            raise ValueError("Expected four or five ratings per item on the 0 to 5 scale")
    tr = [r for r in items if r["split"] == "train"]
    ho = [r for r in items if r["split"] in ("val", "test")]
    t, h = ({r["task"] for r in rows} for rows in (tr, ho))
    if (len(tr), len(ho), len(t), len(h)) != (30, 45, 10, 15) or t & h:
        raise ValueError("Incorrect split or overlapping tasks")
    return by_item


def read_scores(path, manifest, items, rotated):
    """Validate score provenance before collapsing 14's rotations, as in 14."""
    batches = {b["batch_id"]: b for b in manifest["batches"]}
    probes = {p["probe_id"]: p for p in manifest["probes"]}
    raw = {}
    with path.open(newline="", encoding="utf8") as f:
        for row in csv.DictReader(f):
            bid, sep, suffix = row["batch_id"].partition("__rot")
            batch = batches[bid]
            cond = batch["condition"]
            if cond not in KINDS:
                continue
            rot = int(suffix) if sep else 0
            if bool(sep) != rotated or rot not in (0, 1, 2):
                raise ValueError("Invalid rotation")
            slot, ids = int(row["slot"]), batch["probe_ids"]
            if not 1 <= slot <= len(ids) or ids[(slot-1+rot) % len(ids)] != row["probe_id"]:
                raise ValueError("Slot mismatch")
            probe = probes[row["probe_id"]]
            key = row["item"]
            ref = items[key]
            if (any(probe[k] != row[k] for k in ("kind", "item", "task"))
                    or row["kind"] != KINDS[cond] or row["task"] != ref["task"]
                    or ref["candidate_sha256"] != probe["candidate_sha256"]
                    or (cond == "CRIT_TR") != (ref["split"] == "train")):
                raise ValueError("Criterion metadata mismatch")
            score = int(row["score_0_5"])
            if not 0 <= score <= 5 or rot in raw.setdefault(key, {}):
                raise ValueError("Invalid or duplicate score")
            raw[key][rot] = score
    return {k: sorted(d.values())[1] if len(d) == 3 else sum(d.values()) // len(d)
            for k, d in raw.items() if len(d) >= (2 if rotated else 1)}


def modes(a, b):
    return {"astra": a, "opus": b, "min": np.minimum(a, b),
            "mean": (a + b) / 2, "max": np.maximum(a, b)}


def task_draws(tasks, draws):
    """Group index matrices by total row count to handle unequal task sizes."""
    labels, idx = np.unique(tasks, return_inverse=True)
    if len(labels) < 2:
        raise ValueError("Too few matched tasks")
    groups = [np.flatnonzero(idx == i) for i in range(len(labels))]
    sampled = np.random.default_rng(SEED).integers(len(labels), size=(draws, len(labels)))
    buckets = {}
    for choices in sampled:
        rows = np.concatenate([groups[i] for i in choices])
        buckets.setdefault(len(rows), []).append(rows)
    return [np.stack(rows) for rows in buckets.values()]


def correlations(x, y):
    """Pearson and Spearman across rows, including all repetitions of tied items."""
    def corr(a, b):
        dx = a - a.mean(axis=1, keepdims=True)
        dy = b - b.mean(axis=1, keepdims=True)
        denom = np.sqrt((dx**2).sum(axis=1) * (dy**2).sum(axis=1))
        valid = (np.ptp(a, axis=1) > 0) & (np.ptp(b, axis=1) > 0)
        return np.divide((dx*dy).sum(axis=1), denom,
                         out=np.full(len(a), np.nan), where=valid)
    return {"pearson": corr(x, y),
            "spearman": corr(rankdata(x, axis=1), rankdata(y, axis=1))}


def summarize(loss, singles, draws):
    x, y = loss["ev_05"], loss["hum_mean_05"]
    vectors = {k: loss[k] for k in ("rps", "ce", "tvd")}
    vectors.update({f"d_rps_vs_{k}": loss["rps"] - v for k, v in singles.items()})
    vectors.update(mae=np.abs(x-y), bias=x-y, prediction_mean=x, human_mean=y)

    def compute(index):
        out = {k: vec[index].mean(axis=1) for k, vec in vectors.items()}
        out.update(correlations(x[index], y[index]))
        return out

    point = compute(np.arange(len(x))[None, :])
    batches = [compute(ix) for ix in draws]
    result = {}
    for key, val in point.items():
        samples = np.concatenate([b[key] for b in batches])
        samples = samples[np.isfinite(samples)]
        result[key] = {
            "point": float(val[0]) if np.isfinite(val[0]) else None,
            "ci95": np.percentile(samples, [2.5, 97.5]).tolist() if len(samples) else [None, None],
            "finite_draws": len(samples),
        }
    return result


def evaluate(cal, items, scores, draws=DRAWS):
    common = sorted(set(items).intersection(*scores.values()))
    keys = [[i for i in common if (items[i]["split"] == "train") == train]
            for train in (True, False)]
    counts = {}
    for name, group in zip(("train", "heldout"), keys):
        eligible = {i for i in items if (items[i]["split"] == "train") == (name == "train")}
        counts[name] = {"eligible": len(eligible), "matched": len(group),
                        "tasks": len({items[i]["task"] for i in group}),
                        "ratings": sum(len(items[i]["all5_ratings"]) for i in group),
                        "available": {k: len(eligible.intersection(d)) for k, d in scores.items()}}
    if len(keys[0]) < 10 or len(keys[1]) < 10:
        raise ValueError("Too few matched items for the Exp 14 analysis")
    tr, ho = (modes(*(np.array([scores[j][i] for i in group], dtype=float)
                      for j in JUDGES)) for group in keys)
    train_y, held_y = ([items[i]["all5_ratings"] for i in group] for group in keys)
    indices = task_draws([items[i]["task"] for i in keys[1]], draws)
    losses = {}
    for mode in tr:
        predict = cal.fit_ce_ordinal(tr[mode] / 5, train_y)
        losses[mode] = cal.per_item_losses(predict(ho[mode] / 5), held_y)
    singles = {k: losses[k]["rps"] for k in JUDGES}
    return {"counts": counts, "modes": {k: summarize(v, singles, indices)
                                        for k, v in losses.items()}}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    exp = args.root / "experiments"
    cal_file, = exp.glob("07_*/scripts/analysis.py")
    cal = load_calibration(cal_file)
    items = check_items(cal.load_items_verified())  # verifies the original bytes before parsing
    paths = [cal_file]
    result = {"items_sha256": PIN, "seed": SEED, "draws": DRAWS,
              "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__}
    for name, number, manifest, suffix in (
        ("H1_SINGLE", "10", "probes_manifest_public.json", ""),
        ("ENTAIL_MED3", "14", "batches_manifest_public.json", "_entailmed3"),
    ):
        folder, = exp.glob(f"{number}_*/results")
        paths.append(folder / manifest)
        plan = json.loads(paths[-1].read_text())
        scores = {}
        for judge, tag in JUDGES.items():
            paths.append(folder / f"scores_{tag}{suffix}.csv")
            scores[judge] = read_scores(paths[-1], plan, items, number == "14")
        complete = {i: r for i,r in items.items() if len(r["all5_ratings"]) == 5}
        if len(complete) != 45 or sum(r["split"]=="train" for r in complete.values()) != 18:
            raise ValueError("Five-rating counts changed")
        result[name] = evaluate(cal, complete, scores)
        result[name+"_observed"] = evaluate(cal, items, scores)
    result["inputs_sha256"] = {str(p.relative_to(exp)): hashlib.sha256(p.read_bytes()).hexdigest()
                               for p in paths}
    args.out.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
