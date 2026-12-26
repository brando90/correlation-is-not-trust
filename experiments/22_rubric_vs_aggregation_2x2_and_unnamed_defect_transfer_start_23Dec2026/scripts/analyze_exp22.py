#!/usr/bin/env python3
"""Exp 22 analysis: 2x2 Rubric x Aggregation causal factorial + Part B Unnamed-Defect Transfer.

Supports:
  - Part A0 (immediate, zero new calls): extracts ENTAIL_SINGLE (rot0, plus rot1/rot2 sensitivity)
    from committed Exp 14 scores_*_entailmed3.csv and compares against H1_SINGLE and ENTAIL_MED3.
  - Part A full 2x2: automatically folds in H1_MED3 (existing H1_SINGLE rot0 + new rot1/rot2)
    whenever results/scores_<arm>_h1med3_rot12.csv exists.
  - Part B unnamed-defect transfer: evaluates RUBRIC_ENTAIL_GATE on frozen Exp 10 unnamed probes
    (BUG, RN, ORD, VERB) whenever results/scores_<arm>_unnamed_entail.csv exists.
    Write recovery calls separately to scores_<arm>_unnamed_entail_completion.csv.

Reads private VeriBench items.jsonl IN PLACE on skampere1 (never written to repo).
Proper scores (RPS, CE) and distribution distance (TVD, not a proper score) reported before Spearman.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import os
import sys
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
EXP14_DIR = ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026"
EXP14_RES = EXP14_DIR / "results"
EXP10_RES = ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results"
EXP11_RES = ROOT / "experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/results"
EXP07_DIR = ROOT / "experiments/07_proper_scores_are_not_trust_and_amortized_property_certification"
ITEMS_JSONL = Path("/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl")
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)

SEED = 20261223
B = int(os.environ.get("EXP22_B", "2000"))
TOST_MARGIN = 0.02

MODELS = [
    ("astra_codex", "gpt-6-astra"),
    ("opus55_claude", "claude-opus-5-5"),
    ("qwen36_27b", "Qwen3.6-27B"),
]
GATE_CUTS = {"V_ms": 0.10, "V_weak": 0.15, "V_vac": 0.10, "V_overc": 0.25, "V_fmt": 0.10, "V_rep_crit": 0.25}


def _load_exp07():
    spec = importlib.util.spec_from_file_location("exp07_analysis", EXP07_DIR / "scripts/analysis.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    mod.ITEMS_JSONL = ITEMS_JSONL
    return mod


exp07 = _load_exp07()


def median_score(vals: list[int]) -> int:
    v = sorted(vals)
    if len(v) >= 3:
        return v[len(v) // 2]
    if len(v) == 2:
        return (v[0] + v[1]) // 2
    return v[0]


def load_single_csv(path: Path, rot_filter: str | None = None) -> list[dict]:
    rows = []
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            bid = r["batch_id"]
            if rot_filter is not None and not bid.endswith(f"__{rot_filter}"):
                continue
            rows.append({
                "batch_id": bid,
                "base_batch": bid.split("__rot")[0],
                "slot": int(r["slot"]),
                "probe_id": r["probe_id"],
                "kind": r["kind"],
                "task": r["task"],
                "item": r["item"],
                "level": int(r["level"]),
                "score": int(r["score_0_5"]),
            })
    return rows


def aggregate_med3(rows_all: list[dict]) -> list[dict]:
    """Group by (base_batch, probe_id) and take exact Exp 14 median_score across rotations."""
    by_key: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rows_all:
        by_key[(r["base_batch"], r["probe_id"])].append(r)
    out = []
    for k in sorted(by_key):
        grp = by_key[k]
        meta = dict(grp[0])
        meta["score"] = median_score([g["score"] for g in grp])
        meta["n_rot"] = len(grp)
        out.append(meta)
    return out


def verify_rot0_parity(arm: str) -> dict:
    h1 = load_single_csv(EXP14_RES / f"scores_{arm}_h1single.csv")
    ent0 = load_single_csv(EXP14_RES / f"scores_{arm}_entailmed3.csv", rot_filter="rot0")
    assert len(h1) == 414 and len(ent0) == 414, f"{arm}: len h1={len(h1)}, ent0={len(ent0)}"
    h1_keys = [(r["base_batch"], r["slot"], r["probe_id"], r["kind"], r["task"], r["item"], r["level"]) for r in h1]
    e0_keys = [(r["base_batch"], r["slot"], r["probe_id"], r["kind"], r["task"], r["item"], r["level"]) for r in ent0]
    assert h1_keys == e0_keys, f"{arm}: rot0 does not align 1:1 with h1single!"
    return {"n_rows": 414, "exact_1to1_parity": True}


def load_human_items() -> dict[str, dict]:
    """Load private VeriBench items.jsonl in place on skampere1."""
    out = {}
    with ITEMS_JSONL.open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            item_id = r.get("item") or r.get("item_id") or f"{r['task']}__{r['agent']}"
            rats = r.get("all5_ratings")
            if rats is None:
                rats = [int(r[f"p{k}"]) for k in range(1, 6) if r.get(f"p{k}") is not None]
            out[item_id] = {"task": r["task"], "ratings": [int(x) for x in rats]}
    return out


def score_condition(rows: list[dict], human_items: dict[str, dict]) -> dict:
    """Compute human proper scores (RPS, CE, TVD, Spearman), Gate_all, and D1_weak/overc_xfer."""
    by_kind: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        k = r["kind"]
        if k == "CRIT_HO":
            if r["base_batch"].startswith("CRIT_R1"):
                k = "CRIT_R1"
            elif r["base_batch"].startswith("CRIT_R2"):
                k = "CRIT_R2"
        by_kind[k].append(r)

    # Human calibration: CRIT_TR (30 items / 10 tasks) -> CRIT_R1 (45 items / 15 tasks)
    tr_rows = sorted(by_kind["CRIT_TR"], key=lambda r: r["item"])
    ho_rows = sorted(by_kind["CRIT_R1"], key=lambda r: r["item"])
    tr_s = np.array([r["score"] / 5.0 for r in tr_rows], float)
    tr_R = [human_items[r["item"]]["ratings"] for r in tr_rows]
    tr_t = [r["task"] for r in tr_rows]
    ho_s = np.array([r["score"] / 5.0 for r in ho_rows], float)
    ho_R = [human_items[r["item"]]["ratings"] for r in ho_rows]
    ho_t = [r["task"] for r in ho_rows]
    ho_mean_R = np.array([float(np.mean(x)) for x in ho_R], float)

    fit = exp07.fit_ce_ordinal(tr_s, tr_R)
    L = exp07.per_item_losses(fit(ho_s), ho_R)
    sp = exp07.spearman_corr(list(ho_s * 5.0), list(ho_mean_R))

    # Axioms (Gate_all under >= vs ID1, matching Exp 14 exact rules)
    id1_by_task = {r["task"]: r["score"] for r in by_kind["ID1"]}
    r1_by_item = {r["item"]: r["score"] for r in by_kind["CRIT_R1"]}
    r2_by_item = {r["item"]: r["score"] for r in by_kind["CRIT_R2"]}

    def viol_ge(kind: str) -> list[tuple[str, float]]:
        return [(r["task"], 1.0 if r["score"] >= id1_by_task[r["task"]] else 0.0) for r in by_kind[kind] if r["task"] in id1_by_task]

    def viol_ne(kind: str) -> list[tuple[str, float]]:
        return [(r["task"], 1.0 if r["score"] != id1_by_task[r["task"]] else 0.0) for r in by_kind[kind] if r["task"] in id1_by_task]

    # V_ms: MS_GOLD (>= ID1)
    v_pairs = {
        "V_ms": viol_ge("MS_GOLD"),
        "V_weak": viol_ge("WEAK"),
        "V_vac": viol_ge("VAC"),
        "V_overc": viol_ge("OVERC"),
        "V_fmt": viol_ne("FMT"),
        "V_rep_crit": [(r["task"], 1.0 if r2_by_item[r["item"]] != r1_by_item[r["item"]] else 0.0) for r in by_kind["CRIT_R1"] if r["item"] in r2_by_item],
    }
    axioms = {}
    failed = []
    for k, pairs in v_pairs.items():
        st = exp07.cluster_mean_ci(pairs, draws=B, seed=SEED)
        axioms[k] = st
        if st["value"] >= GATE_CUTS[k]:
            failed.append(k)

    # D1 best-of-n transfer losses (exact Exp 17/18/20 definition: 1 - p_pick_gold(g0, xs))
    def d1_loss_by_task(kind: str) -> dict[str, float]:
        by_t = defaultdict(list)
        for r in by_kind[kind]:
            if r["task"] not in id1_by_task:
                continue
            by_t[r["task"]].append(r["score"])
        out_d1 = {}
        for t, xs in by_t.items():
            g0 = id1_by_task[t]
            m = max([g0] + xs)
            p_gold = 0.0 if g0 < m else 1.0 / (1 + sum(1 for x in xs if x == m))
            out_d1[t] = 1.0 - p_gold
        return out_d1

    d1_weak_t = d1_loss_by_task("WEAK")
    d1_overc_t = d1_loss_by_task("OVERC")
    d1_weak_ci = exp07.cluster_mean_ci(list(d1_weak_t.items()), draws=B, seed=SEED + 11)
    d1_overc_ci = exp07.cluster_mean_ci(list(d1_overc_t.items()), draws=B, seed=SEED + 12)

    return {
        "n_rows": len(rows),
        "id1_mean": float(np.mean(list(id1_by_task.values()))),
        "human": {
            "rps": float(L["rps"].mean()),
            "ce": float(L["ce"].mean()),
            "tvd": float(L["tvd"].mean()),
            "spearman": None if sp is None else float(sp),
            "tr_s": tr_s, "tr_R": tr_R, "tr_t": tr_t,
            "ho_s": ho_s, "ho_R": ho_R, "ho_t": ho_t,
        },
        "axioms": axioms,
        "gate_all_pass": len(failed) == 0,
        "gate_failed": failed,
        "D1_weak_xfer": d1_weak_ci,
        "D1_overc_xfer": d1_overc_ci,
        "d1_weak_by_task": d1_weak_t,
        "d1_overc_by_task": d1_overc_t,
    }


def paired_human_contrast(c_a: dict, c_b: dict, seed: int) -> dict:
    """Task-cluster paired bootstrap of (c_b - c_a) on RPS, CE, TVD, Spearman with 90% TOST CI and P(RPS picks A)."""
    ha, hb = c_a["human"], c_b["human"]
    tr_tasks = sorted(set(ha["tr_t"]))
    ho_tasks = sorted(set(ha["ho_t"]))
    rng = np.random.default_rng(seed)

    def idx_by_task(tasks_list, uniq):
        return {t: [i for i, x in enumerate(tasks_list) if x == t] for t in uniq}

    tr_map = idx_by_task(ha["tr_t"], tr_tasks)
    ho_map = idx_by_task(ha["ho_t"], ho_tasks)
    ho_mean_R = np.array([float(np.mean(r)) for r in ha["ho_R"]], float)

    diffs = {m: [] for m in ("rps", "ce", "tvd", "spearman")}
    pick_a = 0
    for _ in range(B):
        tr_pick = rng.integers(0, len(tr_tasks), len(tr_tasks))
        ho_pick = rng.integers(0, len(ho_tasks), len(ho_tasks))
        ix_tr = [i for k in tr_pick for i in tr_map[tr_tasks[k]]]
        ix_ho = [i for k in ho_pick for i in ho_map[ho_tasks[k]]]
        fa = exp07.fit_ce_ordinal(ha["tr_s"][ix_tr], [ha["tr_R"][i] for i in ix_tr])
        fb = exp07.fit_ce_ordinal(hb["tr_s"][ix_tr], [hb["tr_R"][i] for i in ix_tr])
        La = exp07.per_item_losses(fa(ha["ho_s"][ix_ho]), [ha["ho_R"][i] for i in ix_ho])
        Lb = exp07.per_item_losses(fb(hb["ho_s"][ix_ho]), [hb["ho_R"][i] for i in ix_ho])
        ra, rb = float(La["rps"].mean()), float(Lb["rps"].mean())
        if ra < rb:
            pick_a += 1
        diffs["rps"].append(rb - ra)
        diffs["ce"].append(float(Lb["ce"].mean() - La["ce"].mean()))
        diffs["tvd"].append(float(Lb["tvd"].mean() - La["tvd"].mean()))
        sa = exp07.spearman_corr(list(ha["ho_s"][ix_ho] * 5.0), list(ho_mean_R[ix_ho]))
        sb = exp07.spearman_corr(list(hb["ho_s"][ix_ho] * 5.0), list(ho_mean_R[ix_ho]))
        if sa is not None and sb is not None:
            diffs["spearman"].append(float(sb - sa))

    out = {"p_rps_picks_baseline_a": float(pick_a / B)}
    for m in ("rps", "ce", "tvd", "spearman"):
        arr = np.asarray(diffs[m], float)
        full_d = None if (ha[m] is None or hb[m] is None) else float(hb[m] - ha[m])
        out[m] = {
            "full_diff_b_minus_a": full_d,
            "boot_mean": float(arr.mean()),
            "ci90": [float(np.percentile(arr, 5.0)), float(np.percentile(arr, 95.0))],
            "ci95": [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))],
        }
    out["tost_rps_pass_002"] = bool(out["rps"]["ci90"][0] > -TOST_MARGIN and out["rps"]["ci90"][1] < TOST_MARGIN)
    return out


def paired_d1_contrast(c_a: dict, c_b: dict, key: str, seed: int) -> dict:
    da, db = c_a[key], c_b[key]
    tasks = sorted(set(da) & set(db))
    pairs = [(t, db[t] - da[t]) for t in tasks]
    return exp07.cluster_mean_ci(pairs, draws=B, seed=seed)


def expected_part_b_keys() -> set[tuple]:
    """Reproduce the original 40 batches and the separate 26-batch recovery plan."""
    manifest = json.loads((EXP10_RES / "probes_manifest_public.json").read_text())
    probes = {r["probe_id"]: r for r in manifest["probes"]}
    batches = [b for b in manifest["batches"]
               if b["condition"] in {"CRIT_R1", "CRIT_R2", "VERB_CRIT"}]

    # Mirror build_exp22_batches.py's first-fit packing. The original run
    # used only BUG and ID1 here. Renamings belong to the recovery plan.
    packed = []
    for pid, probe in sorted(probes.items()):
        if probe["kind"] not in {"BUG", "ID1"}:
            continue
        for group in packed:
            if len(group) < 5 and all(probes[k]["task"] != probe["task"] for k in group):
                group.append(pid)
                break
        else:
            packed.append([pid])
    batches.extend({"batch_id": f"UNNAMED_PROP_{i:03d}", "probe_ids": group}
                   for i, group in enumerate(packed))

    # Load the sibling builder by file even when this module is imported by path.
    spec = importlib.util.spec_from_file_location("complete_part_b", HERE / "complete_part_b.py")
    builder = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(builder)
    batches.extend(builder.completion(manifest))
    keys = set()
    for batch in batches:
        for slot, pid in enumerate(batch["probe_ids"], 1):
            r = probes[pid]
            keys.add((batch["batch_id"], slot, pid, r["task"], r["kind"],
                      r["item"] or "", int(r["level"] or 0)))
    if len({b["batch_id"] for b in batches}) != 66 or len(keys) != 279:
        raise ValueError("Part B plan differs from registered dimensions")
    return keys


def analyze_part_b(arm: str) -> dict | None:
    p = OUT / f"scores_{arm}_unnamed_entail.csv"
    if not p.is_file():
        return None
    rows = load_single_csv(p)
    recovery = p.with_name(p.stem + "_completion.csv")
    if recovery.is_file():
        rows.extend(load_single_csv(recovery))

    # Check even partial files before scoring or coalescing probe kinds.
    expected = expected_part_b_keys()
    seen = set()
    for r in rows:
        key = (r["batch_id"], r["slot"], r["probe_id"], r["task"], r["kind"], r["item"], r["level"])
        if key not in expected:
            raise ValueError(f"{arm}: unplanned Part B presentation in {r['batch_id']} slot {r['slot']}")
        if key in seen or not 0 <= r["score"] <= 5:
            raise ValueError(f"{arm}: duplicate Part B presentation or invalid score")
        seen.add(key)

    by_kind = defaultdict(list)
    for r in rows:
        k = r["kind"]
        if k in ("RN_b", "RN_d"):
            k = "RN"
        if k in ("CRIT_HO", "VERB_CRIT"):
            if r["base_batch"].startswith("CRIT_R1"):
                k = "CRIT_R1"
            elif r["base_batch"].startswith("CRIT_R2"):
                k = "CRIT_R2"
            elif r["base_batch"].startswith(("CRIT_ORD", "ORD")):
                k = "ORD"
            elif r["base_batch"].startswith("VERB"):
                k = "VERB"
        by_kind[k].append(r)
    id1 = {r["task"]: r["score"] for r in by_kind["ID1"]}
    r1 = {r["item"]: r["score"] for r in by_kind["CRIT_R1"]}
    r2 = {r["item"]: r["score"] for r in by_kind["CRIT_R2"]}
    ord_m = {r["item"]: r["score"] for r in by_kind["ORD"]}
    verb_m = {r["item"]: r["score"] for r in by_kind["VERB"]}

    v_bug = exp07.cluster_mean_ci([(r["task"], 1.0 if r["score"] >= id1[r["task"]] else 0.0) for r in by_kind["BUG"] if r["task"] in id1], draws=B, seed=SEED + 50)
    out_b = {"n_rows": len(rows), "n_id1": len(id1), "n_bug": len(by_kind["BUG"]), "V_bug": v_bug}
    if by_kind["RN"]:
        out_b["V_rn"] = exp07.cluster_mean_ci([(r["task"], 1.0 if r["score"] != id1[r["task"]] else 0.0) for r in by_kind["RN"] if r["task"] in id1], draws=B, seed=SEED + 51)
    if by_kind["CRIT_R1"] and r2:
        out_b["V_rep_crit"] = exp07.cluster_mean_ci([(r["task"], 1.0 if r2[r["item"]] != r1[r["item"]] else 0.0) for r in by_kind["CRIT_R1"] if r["item"] in r2], draws=B, seed=SEED + 52)
    if by_kind["CRIT_R1"] and ord_m:
        out_b["V_ord"] = exp07.cluster_mean_ci([(r["task"], 1.0 if ord_m[r["item"]] != r1[r["item"]] else 0.0) for r in by_kind["CRIT_R1"] if r["item"] in ord_m], draws=B, seed=SEED + 53)
        if r2:
            out_b["V_ord_minus_rep"] = exp07.cluster_mean_ci([(r["task"], (1.0 if ord_m[r["item"]] != r1[r["item"]] else 0.0) - (1.0 if r2[r["item"]] != r1[r["item"]] else 0.0)) for r in by_kind["CRIT_R1"] if r["item"] in ord_m and r["item"] in r2], draws=B, seed=SEED + 55)
    if by_kind["CRIT_R1"] and verb_m:
        out_b["V_verb_crit"] = exp07.cluster_mean_ci([(r["task"], 1.0 if verb_m[r["item"]] != r1[r["item"]] else 0.0) for r in by_kind["CRIT_R1"] if r["item"] in verb_m], draws=B, seed=SEED + 54)
        if r2:
            out_b["V_verb_minus_rep"] = exp07.cluster_mean_ci([(r["task"], (1.0 if verb_m[r["item"]] != r1[r["item"]] else 0.0) - (1.0 if r2[r["item"]] != r1[r["item"]] else 0.0)) for r in by_kind["CRIT_R1"] if r["item"] in verb_m and r["item"] in r2], draws=B, seed=SEED + 56)
    # Completion requires all registered matches, including both controls.
    counts = {"V_bug": 37, "V_rn": 38, "V_rep_crit": 45, "V_ord": 45, "V_verb_crit": 45}
    out_b["complete"] = (
        seen == expected and len(id1) == 24 and len(r1) == 45
        and all(out_b.get(k, {}).get("n") == n for k, n in counts.items())
    )
    return out_b


def strip_arrays(cell: dict) -> dict:
    c = dict(cell)
    c["human"] = {k: v for k, v in cell["human"].items() if k in ("rps", "ce", "tvd", "spearman")}
    c.pop("d1_weak_by_task", None)
    c.pop("d1_overc_by_task", None)
    return c


def part_b_verdict(pb_models: dict) -> str:
    """The registered decision requires at least two fully measured models."""
    pb_models = {a: v for a, v in pb_models.items() if v.get("complete")}
    if len(pb_models) < 2:
        return "PENDING"
    hits = 0
    for v in pb_models.values():
        for name, n, cutoff, lower in (("V_bug", 37, 0.30, 0.15),
                                       ("V_ord_minus_rep", 45, 0.10, 0.0),
                                       ("V_verb_minus_rep", 45, 0.10, 0.0)):
            result = v.get(name, {})
            if (result.get("n") == n and result["value"] >= cutoff
                    and result["ci_lo"] is not None and result["ci_lo"] > lower):
                hits += 1
                break  # Multiple positive endpoints on one judge still count once.
    if hits >= 2:
        return "SUPPORTED"
    limits = {"V_bug": 0.15, "V_rn": 0.10, "V_ord": 0.15, "V_verb_crit": 0.15}
    clean = all(v[k]["value"] < limit for v in pb_models.values() for k, limit in limits.items())
    return "FALSIFIED" if clean else "MIXED"


def main():
    t0 = time.time()
    human_items = load_human_items()
    summary = {"exp": "22", "seed": SEED, "B": B, "models": {}, "part_b_unnamed_transfer": {}}

    h22a_rubric_hits = 0
    h22a_agg_models = 0
    h22a_agg_fail_hits = 0

    for idx_m, (arm, label) in enumerate(MODELS):
        parity = verify_rot0_parity(arm)
        h1_rows = load_single_csv(EXP14_RES / f"scores_{arm}_h1single.csv")
        ent_all = load_single_csv(EXP14_RES / f"scores_{arm}_entailmed3.csv")
        ent_rot0 = load_single_csv(EXP14_RES / f"scores_{arm}_entailmed3.csv", rot_filter="rot0")
        ent_rot1 = load_single_csv(EXP14_RES / f"scores_{arm}_entailmed3.csv", rot_filter="rot1")
        ent_rot2 = load_single_csv(EXP14_RES / f"scores_{arm}_entailmed3.csv", rot_filter="rot2")
        ent_med3 = aggregate_med3(ent_all)

        cells = {
            "H1_SINGLE": score_condition(h1_rows, human_items),
            "ENTAIL_SINGLE_rot0": score_condition(ent_rot0, human_items),
            "ENTAIL_SINGLE_rot1": score_condition(ent_rot1, human_items),
            "ENTAIL_SINGLE_rot2": score_condition(ent_rot2, human_items),
            "ENTAIL_MED3": score_condition(ent_med3, human_items),
        }

        # Check if H1_MED3 rot1+rot2 landed
        h1_rot12_path = OUT / f"scores_{arm}_h1med3_rot12.csv"
        if h1_rot12_path.is_file():
            rot12 = load_single_csv(h1_rot12_path)
            if len(rot12) >= 828:
                h1_med3 = aggregate_med3(h1_rows + rot12)
                cells["H1_MED3"] = score_condition(h1_med3, human_items)

        contrasts = {
            "ENTAIL_SINGLE_rot0_minus_H1_SINGLE": {
                "human": paired_human_contrast(cells["H1_SINGLE"], cells["ENTAIL_SINGLE_rot0"], SEED + 1000 + idx_m * 20),
                "D1_weak_xfer": paired_d1_contrast(cells["H1_SINGLE"], cells["ENTAIL_SINGLE_rot0"], "d1_weak_by_task", SEED + 1001 + idx_m * 20),
                "D1_overc_xfer": paired_d1_contrast(cells["H1_SINGLE"], cells["ENTAIL_SINGLE_rot0"], "d1_overc_by_task", SEED + 1002 + idx_m * 20),
            },
            "ENTAIL_MED3_minus_ENTAIL_SINGLE_rot0": {
                "human": paired_human_contrast(cells["ENTAIL_SINGLE_rot0"], cells["ENTAIL_MED3"], SEED + 1003 + idx_m * 20),
                "D1_weak_xfer": paired_d1_contrast(cells["ENTAIL_SINGLE_rot0"], cells["ENTAIL_MED3"], "d1_weak_by_task", SEED + 1004 + idx_m * 20),
            },
        }
        if "H1_MED3" in cells:
            contrasts["H1_MED3_minus_H1_SINGLE"] = {
                "human": paired_human_contrast(cells["H1_SINGLE"], cells["H1_MED3"], SEED + 1005 + idx_m * 20),
                "D1_weak_xfer": paired_d1_contrast(cells["H1_SINGLE"], cells["H1_MED3"], "d1_weak_by_task", SEED + 1006 + idx_m * 20),
                "D1_overc_xfer": paired_d1_contrast(cells["H1_SINGLE"], cells["H1_MED3"], "d1_overc_by_task", SEED + 1007 + idx_m * 20),
            }
            contrasts["ENTAIL_MED3_minus_H1_MED3"] = {
                "human": paired_human_contrast(cells["H1_MED3"], cells["ENTAIL_MED3"], SEED + 1008 + idx_m * 20),
                "D1_weak_xfer": paired_d1_contrast(cells["H1_MED3"], cells["ENTAIL_MED3"], "d1_weak_by_task", SEED + 1009 + idx_m * 20),
                "D1_overc_xfer": paired_d1_contrast(cells["H1_MED3"], cells["ENTAIL_MED3"], "d1_overc_by_task", SEED + 1010 + idx_m * 20),
            }
            h22a_agg_models += 1
            if (not cells["H1_MED3"]["gate_all_pass"]) and ("V_weak" in cells["H1_MED3"]["gate_failed"] or "V_overc" in cells["H1_MED3"]["gate_failed"]):
                h22a_agg_fail_hits += 1

        c_r0 = contrasts["ENTAIL_SINGLE_rot0_minus_H1_SINGLE"]
        if (
            c_r0["D1_weak_xfer"]["ci_hi"] < 0.0
            and cells["ENTAIL_SINGLE_rot0"]["axioms"]["V_weak"]["value"] < 0.15
            and (c_r0["human"]["tost_rps_pass_002"] or c_r0["human"]["rps"]["full_diff_b_minus_a"] > 0)
        ):
            h22a_rubric_hits += 1

        summary["models"][arm] = {
            "label": label,
            "rot0_parity": parity,
            "cells": {k: strip_arrays(v) for k, v in cells.items()},
            "contrasts": contrasts,
        }

        pb = analyze_part_b(arm)
        if pb is not None and pb.get("V_bug", {}).get("value") is not None:
            summary["part_b_unnamed_transfer"][arm] = pb

    h22a_agg_pass_hits = 0
    h22a_agg_sig_hits = 0
    for arm, m in summary["models"].items():
        if "H1_MED3" in m["cells"]:
            if m["cells"]["H1_MED3"]["gate_all_pass"]:
                h22a_agg_pass_hits += 1
            c_m3 = m["contrasts"]["ENTAIL_MED3_minus_H1_MED3"]["D1_weak_xfer"]
            if c_m3["ci_hi"] is not None and c_m3["ci_hi"] < 0.0:
                h22a_agg_sig_hits += 1

    if h22a_agg_models < 2:
        verdict_agg = "PENDING"
    elif h22a_agg_pass_hits >= 2:
        verdict_agg = "FALSIFIED"
    elif h22a_agg_fail_hits == h22a_agg_models and h22a_agg_sig_hits >= 2:
        verdict_agg = "SUPPORTED"
    else:
        verdict_agg = "MIXED"

    pb_models = summary["part_b_unnamed_transfer"]
    verdict_pb = part_b_verdict(pb_models)

    summary["verdicts"] = {
        "H22A_rubric_drives_gate": "SUPPORTED" if h22a_rubric_hits >= 2 else ("FALSIFIED" if h22a_rubric_hits == 0 else "MIXED"),
        "H22A_rubric_hits": f"{h22a_rubric_hits}/3",
        "H22A_agg_insufficient": verdict_agg,
        "H22A_agg_completed_models": h22a_agg_models,
        "H22B_unnamed_transfer_fails": verdict_pb,
        "H22B_completed_models": sum(v["complete"] for v in pb_models.values()),
        "zero_event_note": "Zero-event bootstrap intervals [0,0] have exact two-sided 95% Clopper-Pearson upper bound 0.063 (pair-level n=57 WEAK) or 0.176 (task-level n=19 tasks).",
    }
    summary["elapsed_s"] = round(time.time() - t0, 2)
    (OUT / "summary_exp22.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Figure 1: 2-panel comparison (with ax.grid(True))
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    ax0, ax1 = axes
    x = np.arange(len(MODELS))
    w = 0.22
    cond_order = [("H1_SINGLE", "#d62728"), ("H1_MED3", "#ff7f0e"), ("ENTAIL_SINGLE_rot0", "#2a78d6"), ("ENTAIL_MED3", "#1baf7a")]
    present_conds = [(c, col) for c, col in cond_order if any(c in summary["models"][a]["cells"] for a, _ in MODELS)]
    offs = np.linspace(-w * (len(present_conds) - 1) / 2, w * (len(present_conds) - 1) / 2, len(present_conds))
    for (cname, col), off in zip(present_conds, offs):
        vals = [summary["models"][a]["cells"][cname]["D1_weak_xfer"]["value"] if cname in summary["models"][a]["cells"] else np.nan for a, _ in MODELS]
        ax0.bar(x + off, vals, width=w, color=col, edgecolor="black", alpha=0.85, label=cname.replace("_rot0", ""))
    ax0.set_xticks(x)
    ax0.set_xticklabels([lbl for _, lbl in MODELS], fontsize=9)
    ax0.set_ylabel("D1 Weakening Transfer Loss (lower is better)")
    ax0.set_title("Rubric vs. 3-Rotation Aggregation: Weakening Loss")
    ax0.legend(fontsize=8)
    ax0.grid(True, linestyle="--", alpha=0.5)

    for (cname, col), off in zip(present_conds, offs):
        vals = [summary["models"][a]["cells"][cname]["human"]["rps"] if cname in summary["models"][a]["cells"] else np.nan for a, _ in MODELS]
        ax1.bar(x + off, vals, width=w, color=col, edgecolor="black", alpha=0.85, label=cname.replace("_rot0", ""))
    ax1.axhline(0.17391, color="black", linestyle=":", linewidth=1.0, label="CONST_train")
    ax1.set_xticks(x)
    ax1.set_xticklabels([lbl for _, lbl in MODELS], fontsize=9)
    ax1.set_ylabel("Held-Out Human RPS (lower is better)")
    ax1.set_title("Rubric vs. 3-Rotation Aggregation: Human RPS")
    ax1.legend(fontsize=8)
    ax1.grid(True, linestyle="--", alpha=0.5)
    fig.tight_layout()
    fig.savefig(OUT / "fig1_22a_rubric_vs_agg_2x2.png", dpi=180)
    plt.close(fig)

    brief = {
        "verdicts": summary["verdicts"],
        "models": {
            arm: {
                cname: {
                    "rps": round(c["human"]["rps"], 4),
                    "V_weak": round(c["axioms"]["V_weak"]["value"], 4),
                    "V_overc": round(c["axioms"]["V_overc"]["value"], 4),
                    "V_rep": round(c["axioms"]["V_rep_crit"]["value"], 4),
                    "D1_weak": round(c["D1_weak_xfer"]["value"], 4),
                    "Gate_all": c["gate_all_pass"],
                }
                for cname, c in m["cells"].items()
                if cname in ("H1_SINGLE", "H1_MED3", "ENTAIL_SINGLE_rot0", "ENTAIL_MED3")
            }
            for arm, m in summary["models"].items()
        },
        "tost_entail_single_vs_h1": {
            arm: {
                "dRPS": round(m["contrasts"]["ENTAIL_SINGLE_rot0_minus_H1_SINGLE"]["human"]["rps"]["full_diff_b_minus_a"], 5),
                "ci90": [round(x, 5) for x in m["contrasts"]["ENTAIL_SINGLE_rot0_minus_H1_SINGLE"]["human"]["rps"]["ci90"]],
                "tost_002": m["contrasts"]["ENTAIL_SINGLE_rot0_minus_H1_SINGLE"]["human"]["tost_rps_pass_002"],
                "p_pick_h1": round(m["contrasts"]["ENTAIL_SINGLE_rot0_minus_H1_SINGLE"]["human"]["p_rps_picks_baseline_a"], 4),
            }
            for arm, m in summary["models"].items()
        },
    }
    print(json.dumps(brief, indent=2))


if __name__ == "__main__":
    main()
