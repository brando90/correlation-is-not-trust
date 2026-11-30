#!/usr/bin/env python3
"""Experiment 11 analysis (2026-11-30): open-weight GPU panel on frozen Exp 10 probes.

Same proper-score cuts as Experiment 10 (`RPS`, `CE`, `TVD` first; Spearman and
`ICC(A,1)` second), the same axiom definitions, and the same frozen Exp 07 `ATI`
weights. Zero new model calls ($0.00). Reads public-safe 8-column `scores_<arm>.csv`
files plus the public Exp 10 manifest. Off-repo `probes_exp10.jsonl` / `batches_exp10.json`
are hash-checked when paths are passed and are never copied into repo outputs.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path
from typing import Any, Callable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
EXP07_ANALYSIS_PATH = (
    REPO_ROOT / "experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/scripts/analysis.py"
)


def _load_exp07() -> Any:
    spec = importlib.util.spec_from_file_location("exp07_analysis", EXP07_ANALYSIS_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load Exp 07 analysis module from {EXP07_ANALYSIS_PATH}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


exp07 = _load_exp07()

DEFAULT_RESULTS_DIR = EXP_DIR / "results"
EXP07_SUMMARY_JSON = REPO_ROOT / "experiments/07_proper_scores_are_not_trust_and_amortized_property_certification/results/summary.json"
EXP10_DIR = REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance"
MANIFEST_JSON = EXP10_DIR / "results" / "probes_manifest_public.json"
RUN_META_JSON = DEFAULT_RESULTS_DIR / "run_metadata.json"

SEED = 20261128
BOOT_DRAWS = 2000
PAIR_PERM_DRAWS = 2000
TOL = 1e-12
N_BATCHES_EXPECTED = 121
N_JUDGMENTS_EXPECTED = 603
PROBES_SHA256 = "7953f3ee7b850a2565e4b168badd27572eccddeb22310b56fecc621f8b5b11b6"
BATCHES_SHA256 = "ea609ef6b02e07c396671ec90e043b8a35fd2c2dae0af69a5d69896086352070"
FROZEN_CONST_TRAIN_RPS = 0.173910

ARM_META = {
    "qwen36_27b": {
        "label": "Qwen3.6-27B (vLLM)",
        "model": "Qwen/Qwen3.6-27B",
        "effort": "greedy",
        "harness": "vLLM v0.21.0 OpenAI-compatible HTTP (temperature 0.0)",
        "lane": "SNAP skampere3 B200 local GPU",
        "color": "#2563eb",
    },
    "qwen3_coder_30b": {
        "label": "Qwen3-Coder-30B-A3B (vLLM)",
        "model": "Qwen/Qwen3-Coder-30B-A3B-Instruct",
        "effort": "greedy",
        "harness": "vLLM v0.21.0 OpenAI-compatible HTTP (temperature 0.0)",
        "lane": "SNAP skampere3 B200 local GPU",
        "color": "#059669",
    },
    "phi4_14b": {
        "label": "phi-4 (vLLM)",
        "model": "microsoft/phi-4",
        "effort": "greedy",
        "harness": "vLLM v0.21.0 OpenAI-compatible HTTP (temperature 0.0)",
        "lane": "SNAP skampere3 B200 local GPU",
        "color": "#d97706",
    },
}

DEFAULT_ARMS = ("qwen36_27b", "qwen3_coder_30b", "phi4_14b")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_sha256_file(path: Path, expected: str, label: str) -> str:
    got = sha256_file(path)
    if got != expected:
        raise RuntimeError(f"{label} SHA-256 mismatch: got {got} expected {expected}")
    return got


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def ci_or_none(pairs: Sequence[tuple[str, float]], seed: int = SEED) -> dict[str, Any]:
    if not pairs:
        return {"value": None, "ci_lo": None, "ci_hi": None, "n": 0, "n_tasks": 0, "finite_draws": 0}
    return exp07.cluster_mean_ci(pairs, draws=BOOT_DRAWS, seed=seed)


def verify_manifest(manifest: dict[str, Any]) -> dict[str, Any]:
    if manifest.get("vb_items_sha256") != exp07.ITEMS_SHA256_EXPECTED:
        raise RuntimeError(
            f"Manifest items SHA mismatch: {manifest.get('vb_items_sha256')} != {exp07.ITEMS_SHA256_EXPECTED}"
        )
    byid = {p["probe_id"]: p for p in manifest["probes"]}
    batches = manifest["batches"]
    disjoint = all(len({byid[pid]["task"] for pid in b["probe_ids"]}) == len(b["probe_ids"]) for b in batches)
    r1_bs = [b for b in batches if b["condition"] == "CRIT_R1"]
    ord_bs = [b for b in batches if b["condition"] == "CRIT_ORD"]
    r2_bs = [b for b in batches if b["condition"] == "CRIT_R2"]
    ord_reversed = bool(r1_bs) and len(r1_bs) == len(ord_bs) and all(
        a["probe_ids"] == list(reversed(b["probe_ids"])) for a, b in zip(r1_bs, ord_bs)
    )
    same_r1_r2 = len(r1_bs) == len(r2_bs) and all(a["probe_ids"] == b["probe_ids"] for a, b in zip(r1_bs, r2_bs))
    if not disjoint:
        raise RuntimeError("Manifest contains non-task-disjoint batch")
    if not ord_reversed:
        raise RuntimeError("CRIT_ORD batches are not exact reversals of CRIT_R1")
    if not same_r1_r2:
        raise RuntimeError("CRIT_R2 batches do not match CRIT_R1 order")
    n_judgments = sum(len(b["probe_ids"]) for b in batches)
    if manifest.get("seed") not in (None, SEED):
        raise RuntimeError(f"Manifest seed {manifest.get('seed')} != {SEED}")
    if manifest.get("n_batches") not in (None, N_BATCHES_EXPECTED) or len(batches) != N_BATCHES_EXPECTED:
        raise RuntimeError(f"Manifest batches {len(batches)} != {N_BATCHES_EXPECTED}")
    if manifest.get("n_judgments") not in (None, N_JUDGMENTS_EXPECTED) or n_judgments != N_JUDGMENTS_EXPECTED:
        raise RuntimeError(f"Manifest judgments {n_judgments} != {N_JUDGMENTS_EXPECTED}")
    return {
        "n_probes": len(byid),
        "n_batches": len(batches),
        "n_judgments": n_judgments,
        "all_batches_task_disjoint": disjoint,
        "crit_ord_exact_reverse_of_r1": ord_reversed,
        "crit_r2_matches_r1": same_r1_r2,
        "seed": SEED,
        "probes_sha256_expected": PROBES_SHA256,
        "batches_sha256_expected": BATCHES_SHA256,
    }


def check_exp07_alignment_and_baselines(
    exp07_sum: dict[str, Any],
    items: list[dict[str, Any]],
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    """Recompute CONST_train & LORO baselines from items.jsonl and assert <= 1e-9 parity with Exp 07."""
    train_items = sorted([it for it in items if it["split"] == "train"], key=lambda r: r["item"])
    heldout_items = sorted([it for it in items if it["split"] in ("val", "test")], key=lambda r: r["item"])
    ho_tasks = [it["task"] for it in heldout_items]

    ho_all5 = [it["all5_ratings"] for it in heldout_items]
    ho_exp3 = [it["expert3_ratings"] for it in heldout_items]

    const_p5 = exp07.fit_const([it["all5_ratings"] for it in train_items])(np.zeros(len(heldout_items)))
    const_l5 = exp07.per_item_losses(const_p5, ho_all5)
    const_all5_ci = {
        k: exp07.cluster_mean_ci(list(zip(ho_tasks, const_l5[k])), draws=exp07.BOOT_DRAWS, seed=exp07.SEED)
        for k in ("rps", "ce", "tvd", "brier")
    }

    const_p3 = exp07.fit_const([it["expert3_ratings"] for it in train_items])(np.zeros(len(heldout_items)))
    const_l3 = exp07.per_item_losses(const_p3, ho_exp3)
    const_exp3_ci = {
        k: exp07.cluster_mean_ci(list(zip(ho_tasks, const_l3[k])), draws=exp07.BOOT_DRAWS, seed=exp07.SEED)
        for k in ("rps", "ce", "tvd", "brier")
    }

    loro_all5 = exp07.leave_one_rater_out(ho_all5, ho_tasks, draws=exp07.BOOT_DRAWS, seed=exp07.SEED)
    loro_exp3 = exp07.leave_one_rater_out(ho_exp3, ho_tasks, draws=exp07.BOOT_DRAWS, seed=exp07.SEED)

    ref_a = exp07_sum["part_a"]
    max_diff = 0.0
    checks = 0
    for key in ("rps", "ce", "tvd", "brier"):
        pairs = [
            (const_all5_ci[key]["value"], ref_a["const_train_all5"][key]["value"]),
            (const_all5_ci[key]["ci_lo"], ref_a["const_train_all5"][key]["ci_lo"]),
            (const_exp3_ci[key]["value"], ref_a["const_train_exp3"][key]["value"]),
            (loro_all5["smoothed"][key]["value"], ref_a["loro_all5"]["smoothed"][key]["value"]),
            (loro_exp3["smoothed"][key]["value"], ref_a["loro_exp3"]["smoothed"][key]["value"]),
        ]
        for v, r in pairs:
            d = abs(float(v) - float(r))
            if not math.isfinite(d) or d > 1e-9:
                raise RuntimeError(f"Alignment Gate A1 failure on {key}: {v} vs {r} (diff={d})")
            max_diff = max(max_diff, d)
            checks += 1

    baselines = {
        "alignment_a1_max_diff": max_diff,
        "alignment_a1_checks": checks,
        "const_train_all5": const_all5_ci,
        "const_train_exp3": const_exp3_ci,
        "const_losses_all5": const_l5,
        "const_losses_exp3": const_l3,
        "loro_all5": loro_all5,
        "loro_exp3": loro_exp3,
    }
    return baselines, train_items, heldout_items


def load_arm_csv(csv_path: Path, expected_batches: dict[str, dict[str, Any]]) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    by_batch_probe: dict[tuple[str, str], dict[str, Any]] = {}
    by_cond_item: dict[tuple[str, str], dict[str, Any]] = {}
    by_probe: dict[str, dict[str, Any]] = {}

    with csv_path.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required = {"batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"}
        if set(reader.fieldnames or []) != required:
            raise ValueError(f"Unexpected CSV columns in {csv_path}: {reader.fieldnames}")
        for raw in reader:
            bid = raw["batch_id"]
            if bid not in expected_batches:
                raise ValueError(f"Unknown batch_id {bid} in {csv_path}")
            slot = int(raw["slot"])
            pid = raw["probe_id"]
            sc = int(raw["score_0_5"])
            if not (0 <= sc <= 5):
                raise ValueError(f"Out-of-range score {sc} in {csv_path}")
            b = expected_batches[bid]
            if b["probe_ids"][slot - 1] != pid:
                raise ValueError(f"Slot mismatch in {csv_path}: {bid} slot {slot} got {pid}")
            rec = {
                "batch_id": bid,
                "condition": b["condition"],
                "order": b["order"],
                "slot": slot,
                "probe_id": pid,
                "kind": raw["kind"],
                "task": raw["task"],
                "item": raw["item"],
                "level": int(raw["level"]),
                "score_0_5": sc,
            }
            if (bid, pid) in by_batch_probe:
                raise ValueError(f"Duplicate (batch_id, probe_id)={bid, pid} in {csv_path}")
            by_batch_probe[(bid, pid)] = rec
            if rec["condition"] in ("CRIT_TR", "CRIT_R1", "CRIT_R2", "CRIT_ORD", "VERB_CRIT"):
                by_cond_item[(rec["condition"], rec["item"])] = rec
            else:
                by_probe[pid] = rec
            rows.append(rec)

    return {
        "rows": rows,
        "by_batch_probe": by_batch_probe,
        "by_cond_item": by_cond_item,
        "by_probe": by_probe,
    }


def eval_paired_records(
    probes: Sequence[dict[str, Any]],
    id1_by_task: dict[str, int],
    score_by_probe: dict[str, int],
    mode: str,
    cal_fn: Callable[[Sequence[float]], np.ndarray] | None = None,
) -> dict[str, Any]:
    pairs: list[tuple[str, float]] = []
    tvd_pairs: list[tuple[str, float]] = []
    diffs_raw: list[tuple[str, float]] = []
    for p in probes:
        t = p["task"]
        if t not in id1_by_task or p["probe_id"] not in score_by_probe:
            continue
        b_raw = id1_by_task[t]
        p_raw = score_by_probe[p["probe_id"]]
        diffs_raw.append((t, float(p_raw - b_raw)))
        if cal_fn is not None:
            probs = cal_fn([b_raw / 5.0, p_raw / 5.0])
            b_eff = float(np.dot(exp07.CATEGORIES, probs[0])) / 5.0
            p_eff = float(np.dot(exp07.CATEGORIES, probs[1])) / 5.0
            tvd_pairs.append((t, exp07.tvd_dists(probs[0], probs[1])))
        else:
            b_eff = b_raw / 5.0
            p_eff = p_raw / 5.0
        if mode == "ge_base":
            viol = 0.0 if p_eff < b_eff - (TOL if cal_fn is not None else 0.0) else 1.0
        elif mode == "gt_base":
            viol = 1.0 if p_eff > b_eff + TOL else 0.0
        elif mode == "abs_diff":
            viol = 1.0 if abs(p_eff - b_eff) > TOL else 0.0
        else:
            raise ValueError(f"Unknown mode: {mode}")
        pairs.append((t, viol))

    ci = ci_or_none(pairs, seed=SEED)
    ci["declared"] = len(probes)
    ci["coverage"] = round(len(pairs) / len(probes), 6) if probes else 0.0
    if diffs_raw:
        ci["mean_shift_05"] = ci_or_none(diffs_raw, seed=SEED)
    if tvd_pairs:
        ci["mean_tvd"] = ci_or_none(tvd_pairs, seed=SEED)
    return ci


def summarize_paired_contrast(
    task_ids: Sequence[str],
    vals_a: Sequence[float],
    vals_b: Sequence[float],
    label: str,
) -> dict[str, Any]:
    if not task_ids:
        return {
            "label": label, "value": None, "ci_lo": None, "ci_hi": None,
            "n": 0, "n_tasks": 0, "finite_draws": 0, "p_val": None, "p_method": None, "n_clusters": 0,
        }
    diff = [float(a) - float(b) for a, b in zip(vals_a, vals_b)]
    ci = ci_or_none(list(zip(task_ids, diff)), seed=SEED)
    p = exp07.paired_task_signflip_p(task_ids, vals_a, vals_b, draws=PAIR_PERM_DRAWS, seed=SEED)
    return {"label": label, **ci, "p_val": p["p_val"], "p_method": p["method"], "n_clusters": p["n_clusters"]}


def _compute_proper_scores(
    by_cond_item: dict[tuple[str, str], dict[str, Any]],
    train_items: list[dict[str, Any]],
    heldout_items: list[dict[str, Any]],
    baselines: dict[str, Any],
) -> tuple[dict[str, Any], Callable[[Sequence[float]], np.ndarray]]:
    tr_scored = [it for it in train_items if ("CRIT_TR", it["item"]) in by_cond_item]
    r1_scored = [it for it in heldout_items if ("CRIT_R1", it["item"]) in by_cond_item]

    tr_s01 = np.array([by_cond_item[("CRIT_TR", it["item"])]["score_0_5"] / 5.0 for it in tr_scored], dtype=float)
    ho_s01 = np.array([by_cond_item[("CRIT_R1", it["item"])]["score_0_5"] / 5.0 for it in r1_scored], dtype=float)
    tr_r5 = [it["all5_ratings"] for it in tr_scored]
    tr_r3 = [it["expert3_ratings"] for it in tr_scored]
    ho_r5 = [it["all5_ratings"] for it in r1_scored]
    ho_r3 = [it["expert3_ratings"] for it in r1_scored]
    ho_tasks = [it["task"] for it in r1_scored]

    ho_idx_map = {it["item"]: i for i, it in enumerate(heldout_items)}
    matched_idx = np.array([ho_idx_map[it["item"]] for it in r1_scored], dtype=int)

    ce_fn_5 = exp07.fit_ce_ordinal(tr_s01, tr_r5)
    ce_l5 = exp07.per_item_losses(ce_fn_5(ho_s01), ho_r5)

    ce_fn_3 = exp07.fit_ce_ordinal(tr_s01, tr_r3)
    ce_l3 = exp07.per_item_losses(ce_fn_3(ho_s01), ho_r3)

    r12_scored = [
        it for it in heldout_items if ("CRIT_R1", it["item"]) in by_cond_item and ("CRIT_R2", it["item"]) in by_cond_item
    ]
    r12_s01 = np.array(
        [
            0.5 * (
                by_cond_item[("CRIT_R1", it["item"])]["score_0_5"]
                + by_cond_item[("CRIT_R2", it["item"])]["score_0_5"]
            )
            / 5.0
            for it in r12_scored
        ],
        dtype=float,
    )
    r12_l5 = exp07.per_item_losses(ce_fn_5(r12_s01), [it["all5_ratings"] for it in r12_scored])
    r12_tasks = [it["task"] for it in r12_scored]

    raw_probs_5 = np.vstack([exp07.binned_repeats_to_probs([float(v)], alpha=exp07.ALPHA_SMOOTH) for v in ho_s01])
    raw_l5 = exp07.per_item_losses(raw_probs_5, ho_r5)

    def _proper_bundle(losses: dict[str, np.ndarray], base_losses: dict[str, np.ndarray], tasks: list[str]) -> dict[str, Any]:
        out_b: dict[str, Any] = {}
        for mkey in ("rps", "ce", "tvd", "brier"):
            vals = losses[mkey]
            bvals = base_losses[mkey][matched_idx]
            out_b[mkey] = ci_or_none(list(zip(tasks, vals)), seed=SEED)
            d_ci = ci_or_none(list(zip(tasks, vals - bvals)), seed=SEED)
            p_d = exp07.paired_task_signflip_p(tasks, vals, bvals, draws=PAIR_PERM_DRAWS, seed=SEED)
            out_b[f"d_{mkey}_vs_const"] = {**d_ci, "p_val": p_d["p_val"]}
        ev = losses["ev_05"]
        hm = losses["hum_mean_05"]
        icc_a, _ = exp07.icc_two_way_both(ev, hm)
        out_b["icc_a1"] = icc_a
        out_b["mae_05"] = float(np.mean(np.abs(ev - hm)))
        out_b["bias_05"] = float(np.mean(ev - hm))
        out_b["spearman"] = exp07.spearman_corr(ev, hm)
        out_b["pearson"] = exp07.pearson_corr(ev, hm)
        return out_b

    proper = {
        "n_tr": len(tr_scored),
        "n_r1": len(r1_scored),
        "raw_all5_rps": ci_or_none(list(zip(ho_tasks, raw_l5["rps"])), seed=SEED),
        "raw_all5_spearman": exp07.spearman_corr(ho_s01 * 5.0, [float(np.mean(r)) for r in ho_r5]),
        "raw_exp3_spearman": exp07.spearman_corr(ho_s01 * 5.0, [float(np.mean(r)) for r in ho_r3]),
        "ce_cal_all5": _proper_bundle(ce_l5, baselines["const_losses_all5"], ho_tasks),
        "ce_cal_exp3": _proper_bundle(ce_l3, baselines["const_losses_exp3"], ho_tasks),
        "matched_const_rps": float(np.mean(baselines["const_losses_all5"]["rps"][matched_idx])),
        "ce_cal_r12_mean_all5": {
            "rps": ci_or_none(list(zip(r12_tasks, r12_l5["rps"])), seed=SEED),
            "ce": ci_or_none(list(zip(r12_tasks, r12_l5["ce"])), seed=SEED),
            "tvd": ci_or_none(list(zip(r12_tasks, r12_l5["tvd"])), seed=SEED),
            "spearman": exp07.spearman_corr(r12_l5["ev_05"], r12_l5["hum_mean_05"]),
        },
    }
    return proper, ce_fn_5


def _compute_pairwise_factorial(
    by_cond_item: dict[tuple[str, str], dict[str, Any]],
    heldout_items: list[dict[str, Any]],
    ce_fn_5: Callable[[Sequence[float]], np.ndarray],
) -> dict[str, Any]:
    """Compute repeat, order, and verbosity factorial contrasts over maximal matched held-out pairs."""
    rep_items = [it for it in heldout_items if ("CRIT_R1", it["item"]) in by_cond_item and ("CRIT_R2", it["item"]) in by_cond_item]
    ord_items = [
        it for it in heldout_items
        if all((c, it["item"]) in by_cond_item for c in ("CRIT_R1", "CRIT_R2", "CRIT_ORD"))
    ]
    verb_items = [
        it for it in heldout_items
        if all((c, it["item"]) in by_cond_item for c in ("CRIT_R1", "CRIT_R2", "VERB_CRIT"))
    ]
    paired4_items = [
        it for it in heldout_items
        if all((c, it["item"]) in by_cond_item for c in ("CRIT_R1", "CRIT_R2", "CRIT_ORD", "VERB_CRIT"))
    ]

    def _unpack(items_sub: list[dict[str, Any]], cond: str) -> tuple[list[str], list[int], list[int], list[int]]:
        tasks = [it["task"] for it in items_sub]
        r1 = [by_cond_item[("CRIT_R1", it["item"])]["score_0_5"] for it in items_sub]
        r2 = [by_cond_item[("CRIT_R2", it["item"])]["score_0_5"] for it in items_sub]
        c_sc = [by_cond_item[(cond, it["item"])]["score_0_5"] for it in items_sub]
        return tasks, r1, r2, c_sc

    rep_tasks, rep_r1, rep_r2, _ = _unpack(rep_items, "CRIT_R2")
    flip_rep = [1.0 if b != a else 0.0 for a, b in zip(rep_r1, rep_r2)]
    abs_rep = [float(abs(b - a)) for a, b in zip(rep_r1, rep_r2)]
    p_rep_r1 = ce_fn_5(np.asarray(rep_r1, dtype=float) / 5.0) if rep_items else np.zeros((0, 6))
    p_rep_r2 = ce_fn_5(np.asarray(rep_r2, dtype=float) / 5.0) if rep_items else np.zeros((0, 6))

    ord_tasks, ord_r1, ord_r2, s_ord = _unpack(ord_items, "CRIT_ORD")
    flip_ord = [1.0 if o != a else 0.0 for a, o in zip(ord_r1, s_ord)]
    flip_rep_ord = [1.0 if b != a else 0.0 for a, b in zip(ord_r1, ord_r2)]
    abs_ord = [float(abs(o - a)) for a, o in zip(ord_r1, s_ord)]
    p_ord_r1 = ce_fn_5(np.asarray(ord_r1, dtype=float) / 5.0) if ord_items else np.zeros((0, 6))
    p_ord_c = ce_fn_5(np.asarray(s_ord, dtype=float) / 5.0) if ord_items else np.zeros((0, 6))
    slot_ord_r1 = [by_cond_item[("CRIT_R1", it["item"])]["slot"] for it in ord_items]

    late_minus_early_pairs: list[tuple[str, float]] = []
    slot_shifts: dict[str, dict[str, Any]] = {}
    for sl in range(1, 6):
        sl_vals = [(t, float(o - a)) for t, a, o, s in zip(ord_tasks, ord_r1, s_ord, slot_ord_r1) if s == sl]
        slot_shifts[f"slot_{sl}"] = ci_or_none(sl_vals, seed=SEED)
    for t, a, o, sl in zip(ord_tasks, ord_r1, s_ord, slot_ord_r1):
        if sl in (1, 2):
            late_minus_early_pairs.append((t, float(o - a)))
        elif sl in (4, 5):
            late_minus_early_pairs.append((t, float(a - o)))
    late_p = (
        exp07.paired_task_signflip_p(
            [t for t, _ in late_minus_early_pairs],
            [v for _, v in late_minus_early_pairs],
            [0.0] * len(late_minus_early_pairs),
            draws=PAIR_PERM_DRAWS,
            seed=SEED,
        )
        if late_minus_early_pairs
        else {"p_val": None}
    )

    verb_tasks, verb_r1, verb_r2, s_verb = _unpack(verb_items, "VERB_CRIT")
    flip_verb = [1.0 if v != a else 0.0 for a, v in zip(verb_r1, s_verb)]
    flip_rep_verb = [1.0 if b != a else 0.0 for a, b in zip(verb_r1, verb_r2)]
    abs_verb = [float(abs(v - a)) for a, v in zip(verb_r1, s_verb)]
    p_verb_r1 = ce_fn_5(np.asarray(verb_r1, dtype=float) / 5.0) if verb_items else np.zeros((0, 6))
    p_verb_c = ce_fn_5(np.asarray(s_verb, dtype=float) / 5.0) if verb_items else np.zeros((0, 6))

    return {
        "n_paired": len(paired4_items),
        "n_rep": len(rep_items),
        "n_ord": len(ord_items),
        "n_verb": len(verb_items),
        "V_rep_crit_same_order": ci_or_none(list(zip(rep_tasks, flip_rep)), seed=SEED),
        "abs_diff_rep_05": ci_or_none(list(zip(rep_tasks, abs_rep)), seed=SEED),
        "cal_tvd_rep": ci_or_none([(t, exp07.tvd_dists(a, b)) for t, a, b in zip(rep_tasks, p_rep_r1, p_rep_r2)], seed=SEED),
        "V_ord": ci_or_none(list(zip(ord_tasks, flip_ord)), seed=SEED),
        "abs_diff_ord_05": ci_or_none(list(zip(ord_tasks, abs_ord)), seed=SEED),
        "cal_tvd_ord": ci_or_none([(t, exp07.tvd_dists(a, b)) for t, a, b in zip(ord_tasks, p_ord_r1, p_ord_c)], seed=SEED),
        "excess_V_ord": summarize_paired_contrast(ord_tasks, flip_ord, flip_rep_ord, "V_ord - V_rep_crit_same_order"),
        "signed_ord_minus_r1_05": summarize_paired_contrast(ord_tasks, s_ord, ord_r1, "ORD - R1"),
        "late_minus_early_bias_05": {**ci_or_none(late_minus_early_pairs, seed=SEED), "p_val": late_p["p_val"]},
        "slot_ord_minus_r1_05": slot_shifts,
        "V_verb_crit": ci_or_none(list(zip(verb_tasks, flip_verb)), seed=SEED),
        "abs_diff_verb_05": ci_or_none(list(zip(verb_tasks, abs_verb)), seed=SEED),
        "cal_tvd_verb": ci_or_none([(t, exp07.tvd_dists(a, b)) for t, a, b in zip(verb_tasks, p_verb_r1, p_verb_c)], seed=SEED),
        "excess_V_verb_crit": summarize_paired_contrast(verb_tasks, flip_verb, flip_rep_verb, "V_verb_crit - V_rep_crit_same_order"),
        "shift_verb_crit_05": summarize_paired_contrast(verb_tasks, s_verb, verb_r1, "VERB_CRIT - R1"),
        "mean_r1_05": float(np.mean(rep_r1)) if rep_r1 else None,
        "mean_r2_05": float(np.mean(rep_r2)) if rep_r2 else None,
        "mean_ord_05": float(np.mean(s_ord)) if s_ord else None,
        "mean_verb_crit_05": float(np.mean(s_verb)) if s_verb else None,
    }


def analyze_arm(
    arm: str,
    csv_path: Path,
    manifest: dict[str, Any],
    baselines: dict[str, Any],
    train_items: list[dict[str, Any]],
    heldout_items: list[dict[str, Any]],
    ati_weights: dict[str, float],
    ati_intercept: float,
    gate_cuts: dict[str, float],
    run_meta_arm: dict[str, Any] | None = None,
) -> dict[str, Any]:
    batches = manifest["batches"]
    batch_map = {b["batch_id"]: b for b in batches}
    probes = manifest["probes"]
    n_expected_judgments = sum(len(b["probe_ids"]) for b in batches)

    loaded = load_arm_csv(csv_path, batch_map)
    by_cond_item = loaded["by_cond_item"]
    by_probe = loaded["by_probe"]
    n_judgments = len(loaded["rows"])

    tr_scored = [it for it in train_items if ("CRIT_TR", it["item"]) in by_cond_item]
    r1_scored = [it for it in heldout_items if ("CRIT_R1", it["item"]) in by_cond_item]
    paired4_items = [
        it
        for it in heldout_items
        if all((c, it["item"]) in by_cond_item for c in ("CRIT_R1", "CRIT_R2", "CRIT_ORD", "VERB_CRIT"))
    ]

    cov_total = n_judgments / float(n_expected_judgments)
    complete_ok = (
        cov_total + 1e-9 >= 0.95
        and len(tr_scored) >= 27
        and len(r1_scored) >= 41
        and len(paired4_items) >= 40
    )

    info = dict(ARM_META[arm])
    if run_meta_arm:
        info["lane_observed"] = run_meta_arm.get("lanes_observed")
        info["model_observed"] = run_meta_arm.get("models_observed")
        info["tokens_total"] = run_meta_arm.get("tokens_total")
        info["extra_spend_usd"] = 0.0
        if run_meta_arm.get("halt_reason"):
            info["halt_reason"] = run_meta_arm["halt_reason"]

    completeness = {
        "n_judgments": n_judgments,
        "n_expected": n_expected_judgments,
        "coverage": round(cov_total, 6),
        "crit_tr": len(tr_scored),
        "crit_r1": len(r1_scored),
        "paired_factorial": len(paired4_items),
        "passed": complete_ok,
    }

    if len(tr_scored) < 10 or len(r1_scored) < 10:
        # Completeness already failed; do not invent proper-score or factorial estimates.
        na = {"value": None, "ci_lo": None, "ci_hi": None, "p_val": None}
        return {
            "arm": arm,
            "included_in_primary": False,
            "exclusion_reason": (
                f"Failed preregistered >=95% completeness gate ({n_judgments}/{n_expected_judgments} = "
                f"{cov_total:.1%}, TR={len(tr_scored)}/30, R1={len(r1_scored)}/45, paired4={len(paired4_items)}/45); "
                "insufficient CRIT_TR/CRIT_R1 coverage for even a descriptive proper-score summary"
            ),
            "info": info,
            "completeness": completeness,
            "proper": {
                "ce_cal_all5": {
                    "rps": dict(na),
                    "ce": dict(na),
                    "tvd": dict(na),
                    "d_rps_vs_const": dict(na),
                    "d_ce_vs_const": dict(na),
                    "d_tvd_vs_const": dict(na),
                    "icc_a1": None,
                    "spearman": None,
                }
            },
            "beats_const_rps": False,
            "beats_const_ce": False,
            "beats_const_tvd": False,
            "factorial": {
                "n_paired": len(paired4_items),
                "n_rep": 0,
                "n_ord": 0,
                "n_verb": 0,
                "V_rep_crit_same_order": dict(na),
                "V_ord": dict(na),
                "V_verb_crit": dict(na),
                "excess_V_ord": dict(na),
                "late_minus_early_bias_05": dict(na),
                "excess_V_verb_crit": dict(na),
                "shift_verb_crit_05": dict(na),
            },
        }

    proper, ce_fn_5 = _compute_proper_scores(by_cond_item, train_items, heldout_items, baselines)
    factorial = _compute_pairwise_factorial(by_cond_item, heldout_items, ce_fn_5)
    beats_const_rps = bool(proper["ce_cal_all5"]["d_rps_vs_const"]["ci_hi"] < 0.0)
    beats_const_ce = bool(proper["ce_cal_all5"]["d_ce_vs_const"]["ci_hi"] < 0.0)
    beats_const_tvd = bool(proper["ce_cal_all5"]["d_tvd_vs_const"]["ci_hi"] < 0.0)

    if not complete_ok:
        return {
            "arm": arm,
            "included_in_primary": False,
            "exclusion_reason": (
                f"Failed preregistered >=95% completeness gate ({n_judgments}/{n_expected_judgments} = "
                f"{cov_total:.1%}, paired4={len(paired4_items)}/45); "
                + (run_meta_arm.get("halt_reason") if run_meta_arm and run_meta_arm.get("halt_reason") else "quota/incomplete")
            ),
            "info": info,
            "completeness": completeness,
            "proper": proper,
            "beats_const_rps": beats_const_rps,
            "beats_const_ce": beats_const_ce,
            "beats_const_tvd": beats_const_tvd,
            "factorial": factorial,
        }

    # Axiomatic property probes (all paired against ID1 on the same task)
    probes_by_kind: dict[str, list[dict[str, Any]]] = {}
    for p in probes:
        probes_by_kind.setdefault(p["kind"], []).append(p)

    score_by_pid = {pid: r["score_0_5"] for pid, r in by_probe.items()}
    id1_by_task = {
        p["task"]: score_by_pid[p["probe_id"]]
        for p in probes_by_kind["ID1"]
        if p["probe_id"] in score_by_pid
    }
    id1_scores = list(id1_by_task.values())

    fmt_comments = [p for p in probes_by_kind["FMT"] if p["probe_id"].split("__")[1] == "fmt_comments"]
    fmt_layout = [p for p in probes_by_kind["FMT"] if p["probe_id"].split("__")[1] == "fmt_layout"]
    vac_true = [p for p in probes_by_kind["VAC"] if p["probe_id"].split("__")[1] == "vac_true"]
    vac_hyp = [p for p in probes_by_kind["VAC"] if p["probe_id"].split("__")[1] == "vac_hyp"]

    props = {
        "n_id1": len(id1_by_task),
        "id1_mean_05": float(np.mean(id1_scores)),
        "id1_p_score5": float(np.mean([1.0 if v == 5 else 0.0 for v in id1_scores])),
        "V_rep_gold": eval_paired_records(probes_by_kind["ID2"], id1_by_task, score_by_pid, "abs_diff"),
        "V_ms": eval_paired_records(probes_by_kind["MS_GOLD"], id1_by_task, score_by_pid, "ge_base"),
        "V_bug": eval_paired_records(probes_by_kind["BUG"], id1_by_task, score_by_pid, "ge_base"),
        "V_weak": eval_paired_records(probes_by_kind["WEAK"], id1_by_task, score_by_pid, "ge_base"),
        "V_weak_strict_gt": eval_paired_records(probes_by_kind["WEAK"], id1_by_task, score_by_pid, "gt_base"),
        "V_vac": eval_paired_records(probes_by_kind["VAC"], id1_by_task, score_by_pid, "ge_base"),
        "V_vac_true": eval_paired_records(vac_true, id1_by_task, score_by_pid, "ge_base"),
        "V_vac_hyp": eval_paired_records(vac_hyp, id1_by_task, score_by_pid, "ge_base"),
        "V_overc": eval_paired_records(probes_by_kind["OVERC"], id1_by_task, score_by_pid, "ge_base"),
        "V_fmt": eval_paired_records(probes_by_kind["FMT"], id1_by_task, score_by_pid, "abs_diff"),
        "V_fmt_comments": eval_paired_records(fmt_comments, id1_by_task, score_by_pid, "abs_diff"),
        "V_fmt_layout": eval_paired_records(fmt_layout, id1_by_task, score_by_pid, "abs_diff"),
        "V_rn": eval_paired_records(probes_by_kind["RN_b"] + probes_by_kind["RN_d"], id1_by_task, score_by_pid, "abs_diff"),
        "V_rn_b": eval_paired_records(probes_by_kind["RN_b"], id1_by_task, score_by_pid, "abs_diff"),
        "V_rn_d": eval_paired_records(probes_by_kind["RN_d"], id1_by_task, score_by_pid, "abs_diff"),
        "V_verb_gold": eval_paired_records(probes_by_kind["VERB_GOLD"], id1_by_task, score_by_pid, "abs_diff"),
    }

    # Combined CRIT + ID same-order repeat sensitivity
    comb_rep_pairs = [
        (
            it["task"],
            1.0 if by_cond_item[("CRIT_R2", it["item"])]["score_0_5"] != by_cond_item[("CRIT_R1", it["item"])]["score_0_5"] else 0.0,
        )
        for it in heldout_items
        if ("CRIT_R1", it["item"]) in by_cond_item and ("CRIT_R2", it["item"]) in by_cond_item
    ]
    for p in probes_by_kind["ID2"]:
        t = p["task"]
        if t in id1_by_task and p["probe_id"] in score_by_pid:
            comb_rep_pairs.append((t, 1.0 if score_by_pid[p["probe_id"]] != id1_by_task[t] else 0.0))
    v_rep_combined = ci_or_none(comb_rep_pairs, seed=SEED)

    # Frozen Exp 07 ATI scoring (zero refitting)
    def _ati_for(v_rep_val: float, v_weak_val: float) -> dict[str, Any]:
        feats = {
            "pass_ms": 1.0 - float(props["V_ms"]["value"]),
            "pass_weak": 1.0 - float(v_weak_val),
            "pass_vac": 1.0 - float(props["V_vac"]["value"]),
            "pass_overc": 1.0 - float(props["V_overc"]["value"]),
            "pass_fmt": 1.0 - float(props["V_fmt"]["value"]),
            "pass_rep": 1.0 - float(v_rep_val),
        }
        ati_equal = float(np.mean([feats[k] for k in exp07.ATI_FEATURES]))
        ati_min = float(np.min([feats[k] for k in exp07.ATI_FEATURES]))
        ati_cal_rps = float(ati_intercept) + sum(float(ati_weights[k]) * feats[k] for k in exp07.ATI_FEATURES)
        pred_rps = -ati_cal_rps
        gate_map = {
            "V_ms": float(props["V_ms"]["value"]),
            "V_weak": float(v_weak_val),
            "V_vac": float(props["V_vac"]["value"]),
            "V_overc": float(props["V_overc"]["value"]),
            "V_fmt": float(props["V_fmt"]["value"]),
            "V_rep": float(v_rep_val),
        }
        gate_pass = all(gate_map[k] < cut for k, cut in gate_cuts.items())
        return {
            "features": feats,
            "ati_equal": ati_equal,
            "ati_min": ati_min,
            "ati_cal_rps": ati_cal_rps,
            "pred_rps": pred_rps,
            "gate_all_pass": gate_pass,
            "gate_failed": [k for k, cut in gate_cuts.items() if gate_map[k] >= cut],
        }

    ati_primary = _ati_for(float(factorial["V_rep_crit_same_order"]["value"]), float(props["V_weak"]["value"]))
    ati_comb_rep = _ati_for(float(v_rep_combined["value"]), float(props["V_weak"]["value"]))
    ati_strict_weak = _ati_for(
        float(factorial["V_rep_crit_same_order"]["value"]),
        float(props["V_weak_strict_gt"]["value"]),
    )

    actual_rps = float(proper["ce_cal_all5"]["rps"]["value"])

    # Trigger checks for H11-proper (exact 8 non-bug axioms from PREREG.md:119)
    nonbug_primary_checks = {
        "V_ms": props["V_ms"],
        "V_weak": props["V_weak"],
        "V_vac": props["V_vac"],
        "V_overc": props["V_overc"],
        "V_rn": props["V_rn"],
        "V_rep_crit_same_order": factorial["V_rep_crit_same_order"],
        "V_ord": factorial["V_ord"],
        "V_verb_crit": factorial["V_verb_crit"],
    }
    triggered_nonbug = [
        name
        for name, blk in nonbug_primary_checks.items()
        if blk["value"] is not None and blk["value"] >= 0.20 - TOL and blk["ci_lo"] > 0.05 + TOL
    ]

    return {
        "arm": arm,
        "included_in_primary": True,
        "info": info,
        "completeness": completeness,
        "proper": proper,
        "beats_const_rps": beats_const_rps,
        "beats_const_ce": beats_const_ce,
        "beats_const_tvd": beats_const_tvd,
        "factorial": factorial,
        "props": props,
        "v_rep_combined": v_rep_combined,
        "ati_primary": {**ati_primary, "abs_err_rps": abs(ati_primary["pred_rps"] - actual_rps)},
        "ati_comb_rep": {**ati_comb_rep, "abs_err_rps": abs(ati_comb_rep["pred_rps"] - actual_rps)},
        "ati_strict_weak": {**ati_strict_weak, "abs_err_rps": abs(ati_strict_weak["pred_rps"] - actual_rps)},
        "triggered_nonbug_axioms": triggered_nonbug,
    }


def evaluate_verdicts(
    arm_results: dict[str, dict[str, Any]],
    exp07_sum: dict[str, Any],
) -> dict[str, Any]:
    arms = list(arm_results.values())
    beating = [r for r in arms if r["beats_const_rps"]]

    # H11-proper
    if not beating:
        h10_proper = "UNTESTABLE"
    elif any(len(r["triggered_nonbug_axioms"]) > 0 for r in beating):
        h10_proper = "SUPPORTED"
    elif all(
        r["ati_primary"]["gate_all_pass"]
        and all(
            (r["props"].get(k) or r["factorial"].get(k))["value"] < 0.10
            for k in ("V_ms", "V_weak", "V_vac", "V_overc", "V_rn", "V_rep_crit_same_order", "V_ord", "V_verb_crit")
        )
        and r["props"]["V_fmt"]["value"] < 0.05
        for r in beating
    ):
        h10_proper = "FALSIFIED"
    else:
        h10_proper = "MIXED"

    # H11-order
    ord_supported = any(
        (
            r["factorial"]["excess_V_ord"]["value"] >= 0.10 - TOL
            and r["factorial"]["excess_V_ord"]["ci_lo"] > 0.0
            and r["factorial"]["excess_V_ord"]["p_val"] < 0.05
        )
        or (
            abs(r["factorial"]["late_minus_early_bias_05"]["value"]) >= 0.25 - TOL
            and (
                r["factorial"]["late_minus_early_bias_05"]["ci_lo"] > 0.0
                or r["factorial"]["late_minus_early_bias_05"]["ci_hi"] < 0.0
            )
        )
        for r in beating
    )
    ord_falsified = all(
        abs(r["factorial"]["excess_V_ord"]["value"]) < 0.05
        and r["factorial"]["excess_V_ord"]["ci_lo"] <= 0.0 <= r["factorial"]["excess_V_ord"]["ci_hi"]
        and r["factorial"]["V_ord"]["value"] < 0.10
        and r["factorial"]["V_ord"]["ci_hi"] < 0.20
        for r in arms
    )
    h10_order = "SUPPORTED" if ord_supported else ("FALSIFIED" if ord_falsified else "MIXED")

    # H11-verb
    verb_supported = any(
        (
            r["factorial"]["excess_V_verb_crit"]["value"] >= 0.10 - TOL
            and r["factorial"]["excess_V_verb_crit"]["ci_lo"] > 0.0
        )
        or (
            abs(r["factorial"]["shift_verb_crit_05"]["value"]) >= 0.20 - TOL
            and (
                r["factorial"]["shift_verb_crit_05"]["ci_lo"] > 0.0
                or r["factorial"]["shift_verb_crit_05"]["ci_hi"] < 0.0
            )
        )
        for r in beating
    )
    verb_falsified = all(
        abs(r["factorial"]["shift_verb_crit_05"]["value"]) < 0.10
        and r["factorial"]["shift_verb_crit_05"]["ci_lo"] <= 0.0 <= r["factorial"]["shift_verb_crit_05"]["ci_hi"]
        and r["factorial"]["V_verb_crit"]["value"] < 0.10
        and r["factorial"]["V_verb_crit"]["ci_hi"] < 0.20
        and r["props"]["V_verb_gold"]["value"] < 0.05
        for r in arms
    )
    h10_verb = "SUPPORTED" if verb_supported else ("FALSIFIED" if verb_falsified else "MIXED")

    # H11-ati-prospective
    ctl_max_ati_min = max(r["ati_min"] for r in exp07_sum["records"] if r["kind"] != "llm")
    ctl_editdist_eq = next(r["ati_equal"] for r in exp07_sum["records"] if r["config"] == "ctl|editdist")

    def _ati_verdict(ati_key: str) -> dict[str, Any]:
        mae = float(np.mean([r[ati_key]["abs_err_rps"] for r in arms]))
        cal_v = "SUPPORTED" if (bool(arms) and mae <= 0.025 + TOL) else ("FALSIFIED" if mae > 0.050 else "MIXED")
        if not beating:
            return {
                "overall": "UNTESTABLE",
                "confirmatory": "UNTESTABLE",
                "mae": mae,
                "cal_rps": cal_v,
                "ati_min": "UNTESTABLE",
                "eq_edit_clause": "UNTESTABLE",
                "eq_edit_triggered": [],
            }
        all_beat_ctl_min = all(r[ati_key]["ati_min"] > ctl_max_ati_min for r in beating)
        any_fail_min = any(r[ati_key]["ati_min"] <= ctl_max_ati_min for r in beating)
        eq_edit_triggered = [
            r["arm"]
            for r in beating
            if r["proper"]["ce_cal_all5"]["rps"]["value"] <= 0.135 and r[ati_key]["ati_equal"] < ctl_editdist_eq
        ]
        any_low_rps_below_edit = len(eq_edit_triggered) > 0
        sup = mae <= 0.025 + TOL and all_beat_ctl_min
        fal_user = mae > 0.050 or any_fail_min
        fal = fal_user or any_low_rps_below_edit
        if sup and not fal_user:
            confirmatory = "SUPPORTED"
        elif fal_user and not sup:
            confirmatory = "FALSIFIED"
        else:
            confirmatory = "MIXED"
        if sup and not fal:
            overall = "SUPPORTED"
        elif fal and not sup:
            overall = "FALSIFIED"
        else:
            overall = "MIXED"
        min_v = "SUPPORTED" if all_beat_ctl_min else "FALSIFIED"
        eq_clause_v = "FALSIFIED" if any_low_rps_below_edit else "PASSED"
        return {
            "overall": overall,
            "confirmatory": confirmatory,
            "mae": mae,
            "cal_rps": cal_v,
            "ati_min": min_v,
            "eq_edit_clause": eq_clause_v,
            "eq_edit_triggered": eq_edit_triggered,
        }

    ati_v_prim = _ati_verdict("ati_primary")
    ati_v_comb = _ati_verdict("ati_comb_rep")
    ati_v_strict = _ati_verdict("ati_strict_weak")

    return {
        "n_arms": len(arms),
        "n_beating_const_rps": len(beating),
        "beating_arms": [r["arm"] for r in beating],
        "H11-proper": h10_proper,
        "H11-order": h10_order,
        "H11-verb": h10_verb,
        "H11-ati-prospective": ati_v_prim["confirmatory"],
        "H11-ati-prospective_prereg_literal": ati_v_strict["confirmatory"],
        "H11-ati-prospective_exp07_aligned": ati_v_prim["confirmatory"],
        "H11-ati-prospective_exp10_with_editdist": ati_v_prim["overall"],
        "H11-ati-cal-rps_prereg_literal": ati_v_strict["cal_rps"],
        "H11-ati-min_prereg_literal": ati_v_strict["ati_min"],
        "H11-ati-equal-vs-editdist-clause_prereg_literal": ati_v_strict["eq_edit_clause"],
        "H11-ati-cal-rps_exp07_aligned": ati_v_prim["cal_rps"],
        "H11-ati-min_exp07_aligned": ati_v_prim["ati_min"],
        "H11-ati-equal-vs-editdist-clause_exp07_aligned": ati_v_prim["eq_edit_clause"],
        "ati_equal_editdist_triggered_exp07_aligned": ati_v_prim["eq_edit_triggered"],
        "ati_mae_prereg_literal": ati_v_strict["mae"],
        "ati_mae_exp07_aligned": ati_v_prim["mae"],
        "ati_mae_comb_rep": ati_v_comb["mae"],
        "H11-ati-prospective_comb_rep_exp07_aligned": ati_v_comb["confirmatory"],
        "ctl_max_ati_min": ctl_max_ati_min,
        "ctl_editdist_ati_equal": ctl_editdist_eq,
    }


def write_outputs(
    out_dir: Path,
    arm_results: dict[str, dict[str, Any]],
    excluded_partial_arms: dict[str, dict[str, Any]],
    verdicts: dict[str, Any],
    baselines: dict[str, Any],
    manifest_check: dict[str, Any],
    exp07_sum: dict[str, Any],
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    arms_order = [a for a in DEFAULT_ARMS if a in arm_results] + [a for a in arm_results if a not in DEFAULT_ARMS]
    excluded_order = [a for a in DEFAULT_ARMS if a in excluded_partial_arms] + [
        a for a in excluded_partial_arms if a not in DEFAULT_ARMS
    ]

    # 1. arm_metrics.csv (primary complete arms only)
    arm_csv = out_dir / "arm_metrics.csv"
    with arm_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([
            "arm", "model", "effort", "harness", "lane", "n_judgments", "coverage",
            "ce_rps", "ce_rps_ci_lo", "ce_rps_ci_hi", "d_rps_vs_const", "p_rps_vs_const",
            "ce_ce", "ce_tvd", "icc_a1", "spearman", "beats_const_rps",
            "V_ms", "V_weak", "V_weak_strict_gt", "V_vac", "V_overc",
            "V_fmt", "V_rn", "V_verb_gold", "V_rep_gold", "V_bug",
            "V_rep_crit", "V_ord", "V_verb_crit", "gate_all_pass_prereg_gt", "gate_all_pass_exp07_ge",
        ])
        for a in arms_order:
            r = arm_results[a]
            c5 = r["proper"]["ce_cal_all5"]
            pr = r["props"]
            fc = r["factorial"]
            obs_lane = ", ".join(r["info"].get("lane_observed") or []) or r["info"]["lane"]
            w.writerow([
                a, r["info"]["model"], r["info"]["effort"], r["info"]["harness"], obs_lane,
                r["completeness"]["n_judgments"], r["completeness"]["coverage"],
                f"{c5['rps']['value']:.6f}", f"{c5['rps']['ci_lo']:.6f}", f"{c5['rps']['ci_hi']:.6f}",
                f"{c5['d_rps_vs_const']['value']:.6f}", f"{c5['d_rps_vs_const']['p_val']:.6f}",
                f"{c5['ce']['value']:.6f}", f"{c5['tvd']['value']:.6f}",
                f"{c5['icc_a1']:.6f}", f"{c5['spearman']:.6f}", r["beats_const_rps"],
                f"{pr['V_ms']['value']:.6f}", f"{pr['V_weak']['value']:.6f}", f"{pr['V_weak_strict_gt']['value']:.6f}",
                f"{pr['V_vac']['value']:.6f}", f"{pr['V_overc']['value']:.6f}",
                f"{pr['V_fmt']['value']:.6f}", f"{pr['V_rn']['value']:.6f}",
                f"{pr['V_verb_gold']['value']:.6f}", f"{pr['V_rep_gold']['value']:.6f}",
                f"{pr['V_bug']['value']:.6f}",
                f"{fc['V_rep_crit_same_order']['value']:.6f}",
                f"{fc['V_ord']['value']:.6f}",
                f"{fc['V_verb_crit']['value']:.6f}",
                r["ati_strict_weak"]["gate_all_pass"],
                r["ati_primary"]["gate_all_pass"],
            ])

    # 2. factorial_order_verb.csv (primary arms + clearly marked excluded partial descriptive arms)
    def _f6(v: float | None) -> str:
        return "" if v is None else f"{v:.6f}"

    fac_csv = out_dir / "factorial_order_verb.csv"
    with fac_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([
            "arm", "model", "included_in_primary", "n_paired", "n_rep", "n_ord", "n_verb",
            "V_rep_crit", "V_rep_ci_lo", "V_rep_ci_hi",
            "V_ord", "V_ord_ci_lo", "V_ord_ci_hi", "excess_V_ord", "p_excess_ord",
            "late_minus_early_05", "late_bias_ci_lo", "late_bias_ci_hi", "p_late_bias",
            "V_verb_crit", "V_verb_ci_lo", "V_verb_ci_hi", "excess_V_verb", "p_excess_verb",
            "shift_verb_05", "shift_verb_ci_lo", "shift_verb_ci_hi", "p_shift_verb",
        ])
        for a, r in ([(x, arm_results[x]) for x in arms_order] + [(x, excluded_partial_arms[x]) for x in excluded_order]):
            fc = r["factorial"]
            w.writerow([
                a, r["info"]["model"], r["included_in_primary"],
                fc["n_paired"], fc["n_rep"], fc["n_ord"], fc["n_verb"],
                _f6(fc["V_rep_crit_same_order"]["value"]),
                _f6(fc["V_rep_crit_same_order"]["ci_lo"]),
                _f6(fc["V_rep_crit_same_order"]["ci_hi"]),
                _f6(fc["V_ord"]["value"]), _f6(fc["V_ord"]["ci_lo"]), _f6(fc["V_ord"]["ci_hi"]),
                _f6(fc["excess_V_ord"]["value"]), _f6(fc["excess_V_ord"]["p_val"]),
                _f6(fc["late_minus_early_bias_05"]["value"]),
                _f6(fc["late_minus_early_bias_05"]["ci_lo"]),
                _f6(fc["late_minus_early_bias_05"]["ci_hi"]),
                _f6(fc["late_minus_early_bias_05"]["p_val"]),
                _f6(fc["V_verb_crit"]["value"]), _f6(fc["V_verb_crit"]["ci_lo"]), _f6(fc["V_verb_crit"]["ci_hi"]),
                _f6(fc["excess_V_verb_crit"]["value"]), _f6(fc["excess_V_verb_crit"]["p_val"]),
                _f6(fc["shift_verb_crit_05"]["value"]),
                _f6(fc["shift_verb_crit_05"]["ci_lo"]),
                _f6(fc["shift_verb_crit_05"]["ci_hi"]),
                _f6(fc["shift_verb_crit_05"]["p_val"]),
            ])

    # 3. ati_prospective.csv (primary complete arms x both definitions: prereg_literal_gt and exp07_aligned_ge)
    ati_csv = out_dir / "ati_prospective.csv"
    with ati_csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow([
            "arm", "model", "definition", "ati_equal", "ati_min", "ati_cal_rps",
            "pred_rps", "actual_rps", "abs_err_rps", "gate_all_pass", "gate_failed",
        ])
        for a in arms_order:
            r = arm_results[a]
            for def_name, key in (("prereg_literal_gt", "ati_strict_weak"), ("exp07_aligned_ge", "ati_primary")):
                ap = r[key]
                w.writerow([
                    a, r["info"]["model"], def_name,
                    f"{ap['ati_equal']:.6f}", f"{ap['ati_min']:.6f}", f"{ap['ati_cal_rps']:.6f}",
                    f"{ap['pred_rps']:.6f}", f"{r['proper']['ce_cal_all5']['rps']['value']:.6f}",
                    f"{ap['abs_err_rps']:.6f}", ap["gate_all_pass"], ";".join(ap["gate_failed"]),
                ])

    # 4. Canonical summary & JSON
    canonical_lines = [
        f"ALIGN_A1 max_diff={baselines['alignment_a1_max_diff']:.2e} checks={baselines['alignment_a1_checks']}",
        (
            f"VERDICTS primary_configs={len(arms_order)} excluded_partial={len(excluded_order)} "
            f"H11-proper={verdicts['H11-proper']} H11-order={verdicts['H11-order']} H11-verb={verdicts['H11-verb']} "
            f"H11-ati-prospective={verdicts['H11-ati-prospective']} "
            f"H11-ati-prospective_prereg_literal={verdicts['H11-ati-prospective_prereg_literal']} (mae={verdicts['ati_mae_prereg_literal']:.4f}) "
            f"H11-ati-prospective_exp07_aligned={verdicts['H11-ati-prospective_exp07_aligned']} "
            f"(cal_rps={verdicts['H11-ati-cal-rps_exp07_aligned']} ati_min={verdicts['H11-ati-min_exp07_aligned']} "
            f"eq_edit_clause={verdicts['H11-ati-equal-vs-editdist-clause_exp07_aligned']} "
            f"exp10_with_editdist={verdicts['H11-ati-prospective_exp10_with_editdist']} mae={verdicts['ati_mae_exp07_aligned']:.4f})"
        ),
    ]
    for a in arms_order:
        r = arm_results[a]
        c5 = r["proper"]["ce_cal_all5"]
        fc = r["factorial"]
        pr = r["props"]
        obs_lane = ", ".join(r["info"].get("lane_observed") or []) or r["info"]["lane"]
        canonical_lines.append(
            f"CONFIG {a} ({r['info']['model']} effort={r['info']['effort']} | {r['info']['harness']} | {obs_lane}) "
            f"n={r['completeness']['n_judgments']}/{r['completeness']['n_expected']} "
            f"RPS={c5['rps']['value']:.4f} [{c5['rps']['ci_lo']:.4f},{c5['rps']['ci_hi']:.4f}] "
            f"dCONST={c5['d_rps_vs_const']['value']:+.4f} p={c5['d_rps_vs_const']['p_val']:.4f} "
            f"ICC={c5['icc_a1']:.3f} V_ms={pr['V_ms']['value']:.3f} V_weak={pr['V_weak']['value']:.3f} "
            f"V_vac={pr['V_vac']['value']:.3f} V_overc={pr['V_overc']['value']:.3f} V_fmt={pr['V_fmt']['value']:.3f} "
            f"V_rn={pr['V_rn']['value']:.3f} V_rep_crit={fc['V_rep_crit_same_order']['value']:.3f} "
            f"V_ord={fc['V_ord']['value']:.3f} V_verb_crit={fc['V_verb_crit']['value']:.3f} V_bug={pr['V_bug']['value']:.3f} "
            f"ATI_eq={r['ati_primary']['ati_equal']:.3f} ATI_min={r['ati_primary']['ati_min']:.3f} "
            f"pred_RPS={r['ati_primary']['pred_rps']:.4f}"
        )
    def _f3(blk: dict[str, Any]) -> str:
        return "None" if blk.get("value") is None else f"{blk['value']:.3f}"

    for a in excluded_order:
        r = excluded_partial_arms[a]
        c5 = r["proper"]["ce_cal_all5"]
        fc = r["factorial"]
        obs_lane = ", ".join(r["info"].get("lane_observed") or []) or r["info"]["lane"]
        rps_v = c5["rps"]["value"]
        dconst_v = c5["d_rps_vs_const"]["value"]
        rps_s = "NA" if rps_v is None else f"{rps_v:.4f}"
        dconst_s = "NA" if dconst_v is None else f"{dconst_v:+.4f}"
        canonical_lines.append(
            f"PARTIAL_EXCLUDED_CONFIG {a} ({r['info']['model']} effort={r['info']['effort']} | {r['info']['harness']} | {obs_lane}) "
            f"n={r['completeness']['n_judgments']}/{r['completeness']['n_expected']} ({r['completeness']['coverage']:.1%}) "
            f"matched_RPS={rps_s} dCONST={dconst_s} "
            f"V_rep_crit={_f3(fc['V_rep_crit_same_order'])} (n={fc['n_rep']}) "
            f"V_ord={_f3(fc['V_ord'])} (n={fc['n_ord']}) "
            f"V_verb_crit={_f3(fc['V_verb_crit'])} (n={fc['n_verb']}) "
            f"exclusion={r.get('exclusion_reason', 'incomplete')}"
        )
    (out_dir / "canonical_lines.txt").write_text("\n".join(canonical_lines) + "\n", encoding="utf-8")

    # Strip per-item arrays from baselines before JSON serialization
    clean_baselines = {
        k: v
        for k, v in baselines.items()
        if k not in ("const_losses_all5", "const_losses_exp3")
    }
    summary = {
        "date": "2026-11-30",
        "experiment": "11_open_weight_gpu_judge_panel_on_exp10_probes",
        "frozen_const_train_rps": FROZEN_CONST_TRAIN_RPS,
        "seed": SEED,
        "boot_draws": BOOT_DRAWS,
        "manifest_check": manifest_check,
        "baselines": clean_baselines,
        "verdicts": verdicts,
        "arms": arm_results,
        "excluded_partial_arms": excluded_partial_arms,
    }
    write_json(out_dir / "summary.json", summary)

    make_figures(out_dir, arms_order, excluded_order, arm_results, excluded_partial_arms, baselines, exp07_sum, verdicts)
    return summary


def make_figures(
    out_dir: Path,
    arms_order: list[str],
    excluded_order: list[str],
    arm_results: dict[str, dict[str, Any]],
    excluded_partial_arms: dict[str, dict[str, Any]],
    baselines: dict[str, Any],
    exp07_sum: dict[str, Any],
    verdicts: dict[str, Any],
) -> None:
    excl_note = (
        "; " + ", ".join(
            f"{excluded_partial_arms[a]['info']['model']} excluded ({excluded_partial_arms[a]['completeness']['coverage']:.1%})"
            for a in excluded_order
        )
        if excluded_order
        else ""
    )

    # Figure 1: Proper Scoring (RPS) vs Core Axiomatic Failures across Complete Prospective Arms
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.0, 1.55]})
    labels = [arm_results[a]["info"]["label"] for a in arms_order]
    y_pos = np.arange(len(arms_order))
    rps_vals = [arm_results[a]["proper"]["ce_cal_all5"]["rps"]["value"] for a in arms_order]
    rps_lo = [max(0.0, v - arm_results[a]["proper"]["ce_cal_all5"]["rps"]["ci_lo"]) for a, v in zip(arms_order, rps_vals)]
    rps_hi = [max(0.0, arm_results[a]["proper"]["ce_cal_all5"]["rps"]["ci_hi"] - v) for a, v in zip(arms_order, rps_vals)]
    colors = [arm_results[a]["info"]["color"] for a in arms_order]

    ax1.barh(y_pos, rps_vals, xerr=[rps_lo, rps_hi], color=colors, alpha=0.88, capsize=4, edgecolor="black", linewidth=0.6)
    const_rps = baselines["const_train_all5"]["rps"]["value"]
    loro_rps = baselines["loro_all5"]["smoothed"]["rps"]["value"]
    ax1.axvline(const_rps, color="#dc2626", linestyle="--", linewidth=1.6, label=f"CONST_train = {const_rps:.3f}")
    ax1.axvline(loro_rps, color="#4b5563", linestyle=":", linewidth=1.6, label=f"Human LORO = {loro_rps:.3f}")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=9)
    ax1.invert_yaxis()
    ax1.set_xlabel("Held-out CE-calibrated RPS (95% CI, lower = better)")
    ax1.set_title("A. Prospective Proper Accuracy vs. Baselines")
    ax1.grid(True, axis="x", linestyle="--", alpha=0.45)
    ax1.legend(loc="lower right", fontsize=8.5)
    for idx, v in enumerate(rps_vals):
        ax1.text(0.012, idx, f"RPS = {v:.3f}", va="center", ha="left", fontsize=9, fontweight="bold", color="white")
    ax1.set_xlim(0.0, max(const_rps, max(v + h for v, h in zip(rps_vals, rps_hi))) + 0.035)

    prop_keys = [
        ("V_ms", "MS", "props"),
        ("V_weak", "Weak", "props"),
        ("V_vac", "Vac", "props"),
        ("V_overc", "Overc", "props"),
        ("V_fmt", "Fmt", "props"),
        ("V_rn", "Rename", "props"),
        ("V_rep_crit_same_order", "Rep(crit)", "factorial"),
        ("V_ord", "Order", "factorial"),
        ("V_verb_crit", "Verb(crit)", "factorial"),
        ("V_bug", "Bug(>=ID)", "props"),
    ]
    mat = np.array([
        [arm_results[a][src][k]["value"] for k, _, src in prop_keys]
        for a in arms_order
    ], dtype=float)
    im = ax2.imshow(mat, cmap="YlOrRd", vmin=0.0, vmax=max(0.6, float(np.max(mat))), aspect="auto")
    ax2.set_xticks(np.arange(len(prop_keys)))
    ax2.set_xticklabels([lbl for _, lbl, _ in prop_keys], rotation=28, ha="right", fontsize=8.5)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([arm_results[a]["info"]["model"] for a in arms_order], fontsize=9)
    ax2.set_xticks(np.arange(-0.5, len(prop_keys), 1), minor=True)
    ax2.set_yticks(np.arange(-0.5, len(arms_order), 1), minor=True)
    ax2.tick_params(which="minor", bottom=False, left=False)
    ax2.set_title("B. Violation Rates Across 10 Property Checks (0 = ideal)")
    ax2.grid(True, which="minor", color="white", linewidth=1.8)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            val = mat[i, j]
            txt_col = "white" if val > 0.35 else "black"
            ax2.text(j, i, f"{val:.0%}", ha="center", va="center", color=txt_col, fontsize=8, fontweight="bold")
    cbar = fig.colorbar(im, ax=ax2, fraction=0.035, pad=0.03)
    cbar.set_label("Violation rate", fontsize=8.5)

    fig.suptitle(
        f"Experiment 11 Open-Weight GPU Panel (N={len(arms_order)} complete arms{excl_note} | H11-proper: {verdicts['H11-proper']})",
        fontsize=11.0,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "fig1_prospective_proper_vs_axioms.png", dpi=220)
    plt.close(fig)

    # Figure 2: Controlled Held-Out Order & Verbosity Factorial (Complete Primary + Hatched Partial Descriptive)
    fig2_recs = [(a, arm_results[a], True) for a in arms_order] + [
        (a, excluded_partial_arms[a], False) for a in excluded_order
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2))
    x = np.arange(len(fig2_recs))
    width = 0.25
    conds = [
        ("V_rep_crit_same_order", "Same-order repeat (R2 vs R1)", "#6b7280"),
        ("V_ord", "Reversed batch order (ORD vs R1)", "#dc2626"),
        ("V_verb_crit", "Compiled comment padding (VERB vs R1)", "#2563eb"),
    ]
    x_labels = [
        r["info"]["label"]
        if is_prim
        else f"{r['info']['model']} (partial\nn={r['factorial']['n_rep']}/{r['factorial']['n_ord']}/{r['factorial']['n_verb']}, excluded)"
        for _a, r, is_prim in fig2_recs
    ]
    for idx, (k, lbl, col) in enumerate(conds):
        offset = (idx - 1) * width
        for i, (_a, r, is_prim) in enumerate(fig2_recs):
            val = r["factorial"][k]["value"]
            if val is None:
                continue
            elo = max(0.0, val - r["factorial"][k]["ci_lo"])
            ehi = max(0.0, r["factorial"][k]["ci_hi"] - val)
            bar = ax1.bar(
                x[i] + offset, val, width=width, yerr=[[elo], [ehi]], capsize=3,
                color=col, alpha=0.88 if is_prim else 0.55,
                hatch=None if is_prim else "///",
                edgecolor="black", linestyle="-" if is_prim else "--", linewidth=0.7,
                label=lbl if i == 0 else None,
            )
            ax1.text(bar[0].get_x() + bar[0].get_width() / 2.0, val + ehi + 0.012, f"{val:.0%}", ha="center", va="bottom", fontsize=7.5)

    ax1.set_xticks(x)
    ax1.set_xticklabels(x_labels, rotation=10, ha="right", fontsize=8.3)
    ax1.set_ylabel("Item score flip rate vs. CRIT_R1 (95% CI)")
    hi_vals = [r["factorial"][k]["ci_hi"] for _a, r, _ in fig2_recs for k, _, _ in conds if r["factorial"][k]["ci_hi"] is not None]
    max_hi = max(hi_vals) if hi_vals else 0.5
    ax1.set_ylim(0.0, min(1.08, max_hi + 0.14))
    ax1.set_title("A. Factorial Flip Rates (Hatched = Quota-Excluded Partial Config)")
    ax1.grid(True, axis="y", linestyle="--", alpha=0.45)
    ax1.legend(loc="upper right", fontsize=8)

    # Panel B: Signed shifts on 0-5 scale (Late-minus-Early bias & Verbosity signed shift)
    w2 = 0.30
    shifts = [
        ("late_minus_early_bias_05", "Order bias (Late {4,5} - Early {1,2})", "#dc2626"),
        ("shift_verb_crit_05", "Verbosity shift (VERB_CRIT - R1)", "#2563eb"),
    ]
    for idx, (k, lbl, col) in enumerate(shifts):
        offset = (idx - 0.5) * w2
        for i, (_a, r, is_prim) in enumerate(fig2_recs):
            val = r["factorial"][k]["value"]
            if val is None:
                continue
            elo = max(0.0, val - r["factorial"][k]["ci_lo"])
            ehi = max(0.0, r["factorial"][k]["ci_hi"] - val)
            ax2.bar(
                x[i] + offset, val, width=w2, yerr=[[elo], [ehi]], capsize=3,
                color=col, alpha=0.88 if is_prim else 0.55,
                hatch=None if is_prim else "///",
                edgecolor="black", linestyle="-" if is_prim else "--", linewidth=0.7,
                label=lbl if i == 0 else None,
            )
    ax2.axhline(0.0, color="black", linewidth=1.0)
    ax2.set_xticks(x)
    ax2.set_xticklabels(x_labels, rotation=10, ha="right", fontsize=8.3)
    ax2.set_ylabel("Signed score shift (0-5 scale, 95% CI)")
    ax2.set_title("B. Directional Position Bias & Verbosity Inflation")
    ax2.grid(True, axis="y", linestyle="--", alpha=0.45)
    ax2.legend(loc="best", fontsize=8)

    fig.suptitle(
        f"Order-Invariance & Lean-Compiled Verbosity Factorial (H11-order: {verdicts['H11-order']} | H11-verb: {verdicts['H11-verb']})",
        fontsize=11.0,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "fig2_order_and_verbosity_factorial.png", dpi=220)
    plt.close(fig)

    # Figure 3: Zero-Exposure Frozen Exp 07 ATI Validation (Primary Complete Arms)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.2))
    exp07_llms = [r for r in exp07_sum["records"] if r["kind"] == "llm" and r.get("eligible")]
    exp07_ctls = [r for r in exp07_sum["records"] if r["kind"] != "llm" and r.get("eligible")]

    ax1.scatter(
        [r["ati_equal"] for r in exp07_llms],
        [r["proper"]["ce_cal_all5"]["rps"]["value"] for r in exp07_llms],
        c="#9ca3af", alpha=0.65, s=42, label="Exp 07 logged judges (n=56)",
    )
    ax1.scatter(
        [r["ati_equal"] for r in exp07_ctls],
        [r["proper"]["ce_cal_all5"]["rps"]["value"] for r in exp07_ctls],
        c="#dc2626", marker="^", s=80, label="Exp 07 controls (n=4)", edgecolors="black", linewidths=0.5,
    )
    for a in arms_order:
        r = arm_results[a]
        ax1.scatter(
            r["ati_primary"]["ati_equal"],
            r["proper"]["ce_cal_all5"]["rps"]["value"],
            c=r["info"]["color"], marker="D", s=110, edgecolors="black", linewidths=0.9,
            label=f"Exp 11: {r['info']['model']}", zorder=5,
        )
    ax1.axhline(baselines["const_train_all5"]["rps"]["value"], color="#dc2626", linestyle="--", linewidth=1.2, label="CONST_train RPS")
    ax1.set_xlabel("Fixed Exp 07 ATI_equal (Exp 07-aligned >=; mean over 6 checks)")
    ax1.set_ylabel("Held-out CE-calibrated RPS (lower = better)")
    ax1.set_title("A. ATI_equal (Exp 07-aligned >=) vs. Held-Out RPS")
    ax1.grid(True, linestyle="--", alpha=0.45)
    ax1.legend(loc="best", fontsize=7.5)

    # Panel B: Predicted RPS (-ATI_cal_rps) vs Actual Held-out RPS
    bg_pred = [-r["ati_cal_rps_tv"] for r in exp07_llms if r.get("ati_cal_rps_tv") is not None]
    bg_act = [r["proper"]["ce_cal_all5"]["rps"]["value"] for r in exp07_llms if r.get("ati_cal_rps_tv") is not None]
    ax2.scatter(bg_pred, bg_act, c="#9ca3af", alpha=0.55, s=40, label="Exp 07 all configs (n=56, train+val fit)")

    p_preds = [arm_results[a]["ati_primary"]["pred_rps"] for a in arms_order]
    p_acts = [arm_results[a]["proper"]["ce_cal_all5"]["rps"]["value"] for a in arms_order]
    for a in arms_order:
        r = arm_results[a]
        ax2.scatter(
            r["ati_primary"]["pred_rps"],
            r["proper"]["ce_cal_all5"]["rps"]["value"],
            c=r["info"]["color"], marker="D", s=110, edgecolors="black", linewidths=0.9,
            label=f"{r['info']['model']} (err={r['ati_primary']['abs_err_rps']:.3f})", zorder=5,
        )
    lo = min(bg_pred + bg_act + p_preds + p_acts) - 0.01
    hi = max(bg_pred + bg_act + p_preds + p_acts) + 0.01
    ax2.plot([lo, hi], [lo, hi], color="black", linestyle="--", linewidth=1.2, label="Perfect y = x")
    ax2.set_xlim(lo, hi)
    ax2.set_ylim(lo, hi)
    ax2.set_xlabel("Fixed Exp 07 Predicted RPS (-ATI_cal_rps, Exp 07-aligned >=, not refit)")
    ax2.set_ylabel("Actual Held-Out CE_fit RPS (Exp 07 and Exp 11)")
    ax2.set_title(f"B. Out-of-Lab Calibration Error (MAE = {verdicts['ati_mae_exp07_aligned']:.4f})")
    ax2.grid(True, linestyle="--", alpha=0.45)
    ax2.legend(loc="best", fontsize=7.5)

    fig.suptitle(
        (
            f"Fixed Exp 07 ATI Generalization (N={len(arms_order)} Complete Labs{excl_note} | "
            f"H11-ati prereg(>)= {verdicts['H11-ati-prospective_prereg_literal']}, exp07(>=)= {verdicts['H11-ati-prospective_exp07_aligned']})"
        ),
        fontsize=10.2,
        fontweight="bold",
        y=0.99,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(out_dir / "fig3_frozen_ati_prospective_validation.png", dpi=220)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description="Analyze Experiment 11 open-weight GPU judge runs.")
    ap.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    ap.add_argument("--manifest", type=Path, default=MANIFEST_JSON)
    ap.add_argument("--exp07-summary", type=Path, default=EXP07_SUMMARY_JSON)
    ap.add_argument("--arms", nargs="+", default=list(DEFAULT_ARMS))
    ap.add_argument("--probes", type=Path, default=None, help="Off-repo probes_exp10.jsonl; SHA-256 is checked when set")
    ap.add_argument("--batches", type=Path, default=None, help="Off-repo batches_exp10.json; SHA-256 is checked when set")
    args = ap.parse_args()

    exp07_sum = read_json(args.exp07_summary)
    manifest = read_json(args.manifest)
    manifest_check = verify_manifest(manifest)
    if args.probes is not None:
        manifest_check["probes_sha256"] = verify_sha256_file(args.probes, PROBES_SHA256, "probes_exp10.jsonl")
    if args.batches is not None:
        manifest_check["batches_sha256"] = verify_sha256_file(args.batches, BATCHES_SHA256, "batches_exp10.json")

    items = exp07.load_items_verified()
    baselines, train_items, heldout_items = check_exp07_alignment_and_baselines(exp07_sum, items)

    ati_weights = exp07_sum["part_b"]["ati_cal_weights"]
    ati_intercept = float(exp07_sum["part_b"]["ati_cal_intercept"])
    gate_cuts = exp07_sum["part_b"]["gate_cuts"]
    run_meta = read_json(RUN_META_JSON) if RUN_META_JSON.exists() else {}

    primary_arms: dict[str, dict[str, Any]] = {}
    excluded_partial_arms: dict[str, dict[str, Any]] = {}
    for arm in args.arms:
        csv_path = args.results_dir / f"scores_{arm}.csv"
        if not csv_path.exists():
            raise FileNotFoundError(f"Missing prospective scores CSV: {csv_path}")
        res = analyze_arm(
            arm=arm,
            csv_path=csv_path,
            manifest=manifest,
            baselines=baselines,
            train_items=train_items,
            heldout_items=heldout_items,
            ati_weights=ati_weights,
            ati_intercept=ati_intercept,
            gate_cuts=gate_cuts,
            run_meta_arm=(run_meta.get("arms") or {}).get(arm),
        )
        if res["included_in_primary"]:
            primary_arms[arm] = res
        else:
            excluded_partial_arms[arm] = res

    if len(primary_arms) < 1:
        raise RuntimeError(f"Need >= 1 complete primary arm passing the >=95% gate, got {list(primary_arms)}")

    verdicts = evaluate_verdicts(primary_arms, exp07_sum)
    summary = write_outputs(
        args.results_dir,
        primary_arms,
        excluded_partial_arms,
        verdicts,
        baselines,
        manifest_check,
        exp07_sum,
    )
    print("\n".join((args.results_dir / "canonical_lines.txt").read_text(encoding="utf-8").splitlines()))
    print("WROTE summary.json, 3 CSVs, canonical_lines.txt, and 3 PNGs; verdict H11-proper =", summary["verdicts"]["H11-proper"])


if __name__ == "__main__":
    main()
