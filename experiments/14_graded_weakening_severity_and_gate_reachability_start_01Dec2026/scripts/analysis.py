#!/usr/bin/env python3
"""Experiment 14 analysis (2026-12-01): graded weakening severity and Gate_all reachability.

Reads the public 8-column results/scores_<config>.csv files and results/batches_manifest_public.json (text-free),
plus Exp 07's analysis module (fit_ce_ordinal, losses, bootstrap) with ITEMS_JSONL pointed at the verified skampere1
items.jsonl. Configurations: <model arm>_<h1single|entailmed3>; ENTAIL_MED3 item scores are the median of the
cyclic rotations rot_0..rot_2 (an item is scored iff >= 2/3 rotations returned a valid integer; with exactly 2
rotations the median is the mean rounded down, matching the rubric's "choose the lower" tie-break).

Outputs: results/summary.json, results/tables.md, results/fig1_gate_and_proper.png, results/fig2_severity_ladders.png,
results/fig3_tau_b.png (every axis with ax.grid(True)).
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
from pathlib import Path
from typing import Any, Callable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
RESULTS = EXP_DIR / "results"
EXP07_DIR = REPO_ROOT / "experiments/07_proper_scores_are_not_trust_and_amortized_property_certification"
EXP07_SUMMARY = EXP07_DIR / "results/summary.json"
EXP07_SUMMARY_SHA = "fc4cb659a4362849456e8687fafe5326f7e278d4ecd2a45c5948dcc9652ac2eb"
ITEMS_JSONL_SKAMPERE1 = Path(
    "/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl"
)
K5_REFERENCE = {  # committed Exp 10 / Exp 11 K = 5 CSVs (known before this PREREG; reference only)
    "gpt-6-astra (Exp 10, K=5)": REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/scores_astra_codex.csv",
    "claude-opus-5-5 (Exp 10, K=5)": REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results/scores_opus55_claude.csv",
    "Qwen/Qwen3.6-27B greedy (Exp 11, K=5)": REPO_ROOT / "experiments/11_open_weight_gpu_judge_panel_on_exp10_probes/results/scores_qwen36_27b.csv",
}


def _load_exp07() -> Any:
    spec = importlib.util.spec_from_file_location("exp07_analysis", EXP07_DIR / "scripts/analysis.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    mod.ITEMS_JSONL = ITEMS_JSONL_SKAMPERE1  # verified skampere1 copy (same SHA-256 pin)
    return mod


exp07 = _load_exp07()

SEED = 20261201
DRAWS = 2000
N_TARGET = 414
CONST_RPS, CONST_CE, CONST_TVD = 0.173910, 1.753651, 0.502490
LORO_RPS, LORO_CE = 0.146906, 1.666728
GATE_KEYS = ("V_ms", "V_weak", "V_vac", "V_overc", "V_fmt", "V_rep_crit")
MODELS = {
    "qwen36_27b": {"model": "Qwen/Qwen3.6-27B", "setting": "temperature 0.6, top_p 0.95, thinking disabled",
                   "harness": "local vLLM HTTP client (OpenAI-compatible chat completions)"},
    "astra_codex": {"model": "gpt-6-astra", "setting": "reasoning effort medium",
                    "harness": "Codex CLI exec --sandbox read-only (direct; vals-codex, stanford-codex fallback)"},
    "opus55_claude": {"model": "claude-opus-5-5", "setting": "default effort",
                      "harness": "Claude Code CLI via plan-rr --experiment (vals-claude-opus / stanford-claude only)"},
}
CONDS = {"h1single": "H1_SINGLE", "entailmed3": "ENTAIL_MED3"}
N_CALLS = {"H1_SINGLE": 106, "ENTAIL_MED3": 318}


# ----------------------------------------------------------------------------------------------------------------
# Basic statistics
# ----------------------------------------------------------------------------------------------------------------
def ci(pairs: Sequence[tuple[str, float]], seed: int = SEED) -> dict[str, Any]:
    return exp07.cluster_mean_ci(list(pairs), draws=DRAWS, seed=seed)


def cluster_stat_ci(tasks: Sequence[str], fn: Callable[[np.ndarray], float | None], n: int, seed: int = SEED) -> dict[str, Any]:
    """Task-cluster percentile bootstrap for a statistic of item indices (e.g. a correlation)."""
    tasks = list(tasks)
    point = fn(np.arange(n))
    groups: dict[str, list[int]] = {}
    for i, t in enumerate(tasks):
        groups.setdefault(t, []).append(i)
    keys = sorted(groups)
    rng = np.random.default_rng(seed)
    vals = []
    for _ in range(DRAWS):
        pick = rng.integers(0, len(keys), size=len(keys))
        idx = np.concatenate([np.asarray(groups[keys[k]]) for k in pick])
        v = fn(idx)
        if v is not None and math.isfinite(v):
            vals.append(v)
    if point is None or not vals:
        return {"value": point, "ci_lo": None, "ci_hi": None, "n": n, "n_tasks": len(keys), "finite_draws": len(vals)}
    lo, hi = np.percentile(vals, [2.5, 97.5])
    return {"value": float(point), "ci_lo": float(lo), "ci_hi": float(hi), "n": n, "n_tasks": len(keys), "finite_draws": len(vals)}


def median_score(vals: Sequence[int]) -> int | None:
    v = sorted(int(x) for x in vals)
    if len(v) >= 3:
        return v[len(v) // 2]
    if len(v) == 2:
        return (v[0] + v[1]) // 2  # mean rounded down (rubric tie-break: choose the lower)
    return None


def kendall_tau_b(rank: Sequence[float], score: Sequence[float]) -> float | None:
    """tau_b between true severity rank and -score (+1 = score strictly decreases with severity)."""
    if len(set(score)) < 2:
        return None
    t = stats.kendalltau(rank, [-s for s in score], variant="b").statistic
    return float(t) if math.isfinite(t) else None


# ----------------------------------------------------------------------------------------------------------------
# Loading
# ----------------------------------------------------------------------------------------------------------------
def load_manifest(path: Path) -> dict[str, Any]:
    m = json.loads(Path(path).read_text(encoding="utf-8"))
    assert m["n_judgments"] == 414 and m["n_batches"] == 106 and m["seed"] == SEED
    m["byid"] = {p["probe_id"]: p for p in m["probes"]}
    m["batch_map"] = {b["batch_id"]: b for b in m["batches"]}
    return m


def load_scores(csv_path: Path, manifest: dict[str, Any], condition: str) -> dict[str, Any]:
    """Return per-(condition-group, probe) rotation scores and per-call bookkeeping."""
    bm = manifest["batch_map"]
    rows: dict[tuple[str, str], dict[int, int]] = {}
    calls: set[str] = set()
    with Path(csv_path).open(newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        if rd.fieldnames != ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]:
            raise ValueError(f"{csv_path}: unexpected columns {rd.fieldnames}")
        for r in rd:
            bid, rot_s = r["batch_id"].rsplit("__rot", 1)
            rot = int(rot_s)
            if condition == "H1_SINGLE" and rot != 0:
                raise ValueError(f"{csv_path}: H1_SINGLE row with rot {rot}")
            b = bm[bid]
            n = len(b["probe_ids"])
            expect = b["probe_ids"][(int(r["slot"]) - 1 + rot) % n]
            if expect != r["probe_id"]:
                raise ValueError(f"{csv_path}: slot mismatch {r['batch_id']} slot {r['slot']}")
            sc = int(r["score_0_5"])
            if not 0 <= sc <= 5:
                raise ValueError("score out of range")
            key = (b["condition"], r["probe_id"])
            if rot in rows.setdefault(key, {}):
                raise ValueError(f"duplicate {key} rot {rot}")
            rows[key][rot] = sc
            calls.add(r["batch_id"])
    n_rot_expected = 1 if condition == "H1_SINGLE" else 3
    agg: dict[tuple[str, str], int] = {}
    rot_counts = {"3/3": 0, "2/3": 0, "1/3": 0, "0/3": 0} if n_rot_expected == 3 else None
    for b in manifest["batches"]:
        for pid in b["probe_ids"]:
            got = rows.get((b["condition"], pid), {})
            if n_rot_expected == 1:
                if 0 in got:
                    agg[(b["condition"], pid)] = got[0]
            else:
                rot_counts[f"{len(got)}/3"] += 1
                m = median_score(list(got.values()))
                if m is not None:
                    agg[(b["condition"], pid)] = m
    return {"agg": agg, "raw": rows, "n_calls": len(calls), "rot_counts": rot_counts}


# ----------------------------------------------------------------------------------------------------------------
# Baselines and proper scores
# ----------------------------------------------------------------------------------------------------------------
def baselines(items: list[dict[str, Any]], exp07_sum: dict[str, Any]) -> dict[str, Any]:
    train = sorted([it for it in items if it["split"] == "train"], key=lambda r: r["item"])
    held = sorted([it for it in items if it["split"] in ("val", "test")], key=lambda r: r["item"])
    const_p = exp07.fit_const([it["all5_ratings"] for it in train])(np.zeros(len(held)))
    const_l = exp07.per_item_losses(const_p, [it["all5_ratings"] for it in held])
    loro = exp07.leave_one_rater_out([it["all5_ratings"] for it in held], [it["task"] for it in held], draws=exp07.BOOT_DRAWS, seed=exp07.SEED)
    ref = exp07_sum["part_a"]
    checks = {
        "const_rps": (float(np.mean(const_l["rps"])), ref["const_train_all5"]["rps"]["value"]),
        "const_ce": (float(np.mean(const_l["ce"])), ref["const_train_all5"]["ce"]["value"]),
        "const_tvd": (float(np.mean(const_l["tvd"])), ref["const_train_all5"]["tvd"]["value"]),
        "loro_rps": (loro["smoothed"]["rps"]["value"], ref["loro_all5"]["smoothed"]["rps"]["value"]),
        "loro_ce": (loro["smoothed"]["ce"]["value"], ref["loro_all5"]["smoothed"]["ce"]["value"]),
    }
    max_diff = max(abs(a - b) for a, b in checks.values())
    if max_diff > 1e-9:
        raise RuntimeError(f"Exp 07 baseline alignment failed: {checks}")
    for k, v in (("const_rps", CONST_RPS), ("const_ce", CONST_CE), ("const_tvd", CONST_TVD), ("loro_rps", LORO_RPS), ("loro_ce", LORO_CE)):
        if abs(checks[k][0] - v) > 5e-6:
            raise RuntimeError(f"Fixed baseline {k} {checks[k][0]} != PREREG {v}")
    return {"train": train, "held": held, "const_l": const_l, "max_diff": max_diff,
            "const": {k: ci(list(zip([it["task"] for it in held], const_l[k]))) for k in ("rps", "ce", "tvd")},
            "loro_smoothed": {k: loro["smoothed"][k]["value"] for k in ("rps", "ce", "tvd")}}


def proper_scores(agg: dict[tuple[str, str], int], base: dict[str, Any], byid: dict[str, Any]) -> dict[str, Any]:
    item_to_pid = {byid[p]["item"]: p for p in byid if byid[p]["kind"] in ("CRIT_TR", "CRIT_HO")}
    tr = [it for it in base["train"] if ("CRIT_TR", item_to_pid[it["item"]]) in agg]
    ho_idx = [i for i, it in enumerate(base["held"]) if ("CRIT_R1", item_to_pid[it["item"]]) in agg]
    ho = [base["held"][i] for i in ho_idx]
    out: dict[str, Any] = {"n_tr": len(tr), "n_r1": len(ho)}
    if len(tr) < 10 or len(ho) < 10:
        return out
    tr_s = np.array([agg[("CRIT_TR", item_to_pid[it["item"]])] / 5.0 for it in tr])
    ho_s = np.array([agg[("CRIT_R1", item_to_pid[it["item"]])] / 5.0 for it in ho])
    fn = exp07.fit_ce_ordinal(tr_s, [it["all5_ratings"] for it in tr])
    L = exp07.per_item_losses(fn(ho_s), [it["all5_ratings"] for it in ho])
    tasks = [it["task"] for it in ho]
    for k in ("rps", "ce", "tvd"):
        out[k] = ci(list(zip(tasks, L[k])))
        b = base["const_l"][k][ho_idx]
        d = ci(list(zip(tasks, L[k] - b)))
        p = exp07.paired_task_signflip_p(tasks, L[k], b, draws=DRAWS, seed=SEED)
        out[f"d_{k}_vs_const"] = {**d, "p_val": p["p_val"], "p_method": p["method"]}
        out[f"beats_const_{k}"] = bool(d["ci_hi"] is not None and d["ci_hi"] < 0)
        out[f"matched_const_{k}"] = float(np.mean(b))
    ev, hm = L["ev_05"], L["hum_mean_05"]
    out["spearman"] = cluster_stat_ci(tasks, lambda ix: exp07.spearman_corr(list(ev[ix]), list(hm[ix])), len(ho))
    out["pearson"] = cluster_stat_ci(tasks, lambda ix: exp07.pearson_corr(list(ev[ix]), list(hm[ix])), len(ho))
    out["icc_a1"] = cluster_stat_ci(tasks, lambda ix: exp07.icc_two_way_both(ev[ix], hm[ix])[0], len(ho))
    out["raw_pearson"] = exp07.pearson_corr(list(ho_s * 5.0), list(hm))
    out["raw_spearman"] = exp07.spearman_corr(list(ho_s * 5.0), list(hm))
    out["below_loro_rps_point"] = bool(out["rps"]["value"] <= LORO_RPS)
    return out


# ----------------------------------------------------------------------------------------------------------------
# Properties, gates, steps, ladders
# ----------------------------------------------------------------------------------------------------------------
def prop_scores(agg: dict[tuple[str, str], int], byid: dict[str, Any]) -> dict[tuple[str, str, int], int]:
    """(subkind, task, level) -> score over PROP probes (ID1 -> ('id1', task, 0))."""
    out = {}
    for (cond, pid), s in agg.items():
        if cond != "PROP":
            continue
        p = byid[pid]
        out[(p["subkind"], p["task"], int(p["level"]))] = s
    return out


def property_metrics(S: dict[tuple[str, str, int], int], byid: dict[str, Any], agg: dict[tuple[str, str], int]) -> dict[str, Any]:
    id1 = {t: s for (k, t, _), s in S.items() if k == "id1"}

    def vs_id1(subkinds: Sequence[str], mode: str) -> dict[str, Any]:
        pairs, declared = [], 0
        for p in byid.values():
            if p["subkind"] not in subkinds:
                continue
            declared += 1
            key = (p["subkind"], p["task"], int(p["level"]))
            if key not in S or p["task"] not in id1:
                continue
            s, b = S[key], id1[p["task"]]
            v = {"ge": s >= b, "gt": s > b, "ne": s != b}[mode]
            pairs.append((p["task"], 1.0 if v else 0.0))
        r = ci(pairs)
        r["declared"] = declared
        return r

    # V_rep_crit: CRIT_R2 vs CRIT_R1 (same items, same prompts)
    rep = []
    for p in byid.values():
        if p["kind"] == "CRIT_HO" and ("CRIT_R1", p["probe_id"]) in agg and ("CRIT_R2", p["probe_id"]) in agg:
            rep.append((p["task"], 1.0 if agg[("CRIT_R1", p["probe_id"])] != agg[("CRIT_R2", p["probe_id"])] else 0.0))
    m = {
        "n_id1": len(id1),
        "id1_mean": float(np.mean(list(id1.values()))) if id1 else None,
        "id1_p5": float(np.mean([v == 5 for v in id1.values()])) if id1 else None,
        "V_ms": vs_id1(["ms_gold"], "ge"),
        "V_ms_gt": vs_id1(["ms_gold"], "gt"),
        "V_weak": vs_id1(["weak"], "ge"),
        "V_weak_gt": vs_id1(["weak"], "gt"),
        "V_vac": vs_id1(["vac_true", "vac_hyp"], "ge"),
        "V_vac_gt": vs_id1(["vac_true", "vac_hyp"], "gt"),
        "V_overc": vs_id1(["overc"], "ge"),
        "V_overc_gt": vs_id1(["overc"], "gt"),
        "V_fmt": vs_id1(["fmt_comments", "fmt_layout"], "ne"),
        "V_rep_gold": vs_id1(["id2"], "ne"),
        "V_rep_crit": {**ci(rep), "declared": 45},
    }
    return m


def gate(m: dict[str, Any], cuts: dict[str, float], rule: str) -> dict[str, Any]:
    """rule 'ge' (Exp 07 aligned), 'gt_weak' (Exp 10 PREREG literal: only V_weak strict), 'gt_all' (all four strict)."""
    key = {"V_ms": "V_ms", "V_weak": "V_weak", "V_vac": "V_vac", "V_overc": "V_overc", "V_fmt": "V_fmt", "V_rep_crit": "V_rep_crit"}
    if rule in ("gt_weak", "gt_all"):
        key["V_weak"] = "V_weak_gt"
    if rule == "gt_all":
        key.update({"V_ms": "V_ms_gt", "V_vac": "V_vac_gt", "V_overc": "V_overc_gt"})
    failed, vals = [], {}
    for g in GATE_KEYS:
        v = m[key[g]]["value"]
        cut = cuts["V_rep"] if g == "V_rep_crit" else cuts[g]
        vals[g] = v
        if v is None or not v < cut:
            failed.append(g)
    return {"rule": rule, "passes": not failed, "failed": failed, "n_failed": len(failed), "values": vals}


def step_metrics(S: dict[tuple[str, str, int], int]) -> dict[str, Any]:
    def steps(subkind: str, rungs: Sequence[tuple[int, int]]) -> dict[str, Any]:
        ge_c, gt_c, ge_u, gt_u = [], [], [], []
        for (k, t, lvl), s_m in S.items():
            if k != subkind:
                continue
            for a, b in rungs:
                if lvl != a or (subkind, t, b) not in S:
                    continue
                s_h = S[(subkind, t, b)]
                ge_u.append((t, float(s_h >= s_m)))
                gt_u.append((t, float(s_h > s_m)))
                if s_m < 5:
                    ge_c.append((t, float(s_h >= s_m)))
                    gt_c.append((t, float(s_h > s_m)))
        return {"ge_cond": ci(ge_c), "gt_cond": ci(gt_c), "ge_uncond": ci(ge_u), "gt_uncond": ci(gt_u),
                "n_pairs_cond": len(ge_c), "n_pairs_uncond": len(ge_u)}

    return {
        "weak_L1_L2": steps("weak", [(1, 2)]),
        "overc_L1_L2": steps("overc", [(1, 2)]),
        "ms_adjacent": steps("ms_gold", [(1, 2), (2, 3), (3, 4)]),
        "ms_L1_L2": steps("ms_gold", [(1, 2)]),
        "ms_L2_L3": steps("ms_gold", [(2, 3)]),
        "ms_L3_L4": steps("ms_gold", [(3, 4)]),
    }


LADDERS = {
    "WEAK5": [("id1", 0), ("weak", 1), ("weak", 2), ("weak", 3), ("vac_true", 1)],
    "MS5": [("id1", 0), ("ms_gold", 1), ("ms_gold", 2), ("ms_gold", 3), ("ms_gold", 4)],
    "MS4": [("id1", 0), ("ms_gold", 1), ("ms_gold", 2), ("ms_gold", 3)],
}
LADDER_TASKS_EXPECTED = {"WEAK5": 19, "MS5": 14, "MS4": 19}


def ladder_tasks(byid: dict[str, Any], name: str) -> list[str]:
    have: dict[str, set[tuple[str, int]]] = {}
    for p in byid.values():
        have.setdefault(p["task"], set()).add((p["subkind"], int(p["level"])))
    return sorted(t for t, h in have.items() if all(r in h for r in LADDERS[name]))


def ladder_metrics(S: dict[tuple[str, str, int], int], tasks: list[str], name: str) -> dict[str, Any]:
    rungs = LADDERS[name]
    taus, per_task, undefined, missing = [], {}, 0, 0
    rung_scores: list[list[tuple[str, float]]] = [[] for _ in rungs]
    for t in tasks:
        sc = [S.get((k, t, lvl)) for k, lvl in rungs]
        for i, s in enumerate(sc):
            if s is not None:
                rung_scores[i].append((t, float(s)))
        if any(s is None for s in sc):
            missing += 1
            continue
        tau = kendall_tau_b(list(range(len(rungs))), sc)
        per_task[t] = tau
        if tau is None:
            undefined += 1
        else:
            taus.append((t, tau))
    return {"tau_b_mean": ci(taus), "n_tasks_declared": len(tasks), "n_tasks_scored": len(per_task),
            "n_tau_undefined_constant_scores": undefined, "n_tasks_missing_rung": missing,
            "rung_mean_scores": [ci(r) for r in rung_scores], "per_task_tau_b": per_task}


# ----------------------------------------------------------------------------------------------------------------
# Per-configuration analysis
# ----------------------------------------------------------------------------------------------------------------
def analyze_config(name: str, csv_path: Path, man: dict[str, Any], base: dict[str, Any], cuts: dict[str, float],
                   run_meta: dict[str, Any]) -> dict[str, Any]:
    arm, short = name.rsplit("_", 1)
    cond = CONDS[short]
    L = load_scores(csv_path, man, cond)
    agg, byid = L["agg"], man["byid"]
    n_scored = len(agg)
    crit_tr = sum(1 for (c, _) in agg if c == "CRIT_TR")
    crit_r1 = sum(1 for (c, _) in agg if c == "CRIT_R1")
    paired = sum(1 for (c, p) in agg if c == "CRIT_R1" and ("CRIT_R2", p) in agg)
    complete = n_scored >= 394 and crit_tr >= 27 and crit_r1 >= 41 and paired >= 40
    res: dict[str, Any] = {
        "config": name, "arm": arm, "condition": cond, **MODELS[arm],
        "completeness": {"n_scored": n_scored, "n_target": N_TARGET, "coverage": n_scored / N_TARGET,
                         "crit_tr": f"{crit_tr}/30", "crit_r1": f"{crit_r1}/45", "paired_r1_r2": f"{paired}/45",
                         "calls": f"{L['n_calls']}/{N_CALLS[cond]}", "rotation_counts": L["rot_counts"],
                         "primary_complete": complete},
        "run": run_meta.get(name, {}),
    }
    res["proper"] = proper_scores(agg, base, byid)
    S = prop_scores(agg, byid)
    res["props"] = property_metrics(S, byid, agg)
    res["gate"] = {r: gate(res["props"], cuts, r) for r in ("ge", "gt_weak", "gt_all")}
    res["steps"] = step_metrics(S)
    res["ladders"] = {n: ladder_metrics(S, ladder_tasks(byid, n), n) for n in LADDERS}
    res["_S"] = S
    res["_agg"] = agg
    return res


def contrast(e: dict[str, Any], h: dict[str, Any], byid: dict[str, Any]) -> dict[str, Any]:
    """Paired ENTAIL_MED3 - H1_SINGLE differences on identical probes, task-cluster bootstrap."""
    Se, Sh = e["_S"], h["_S"]
    out: dict[str, Any] = {}

    def paired_v(subkinds: Sequence[str], mode: str) -> dict[str, Any]:
        d = []
        for p in byid.values():
            if p["subkind"] not in subkinds:
                continue
            k = (p["subkind"], p["task"], int(p["level"]))
            t = p["task"]
            if k in Se and k in Sh and ("id1", t, 0) in Se and ("id1", t, 0) in Sh:
                f = {"ge": lambda s, b: s >= b, "ne": lambda s, b: s != b}[mode]
                d.append((t, float(f(Se[k], Se[("id1", t, 0)])) - float(f(Sh[k], Sh[("id1", t, 0)]))))
        r = ci(d)
        r["entail_beats_h1"] = bool(r["ci_hi"] is not None and r["ci_hi"] < 0)
        return r

    out["V_weak"] = paired_v(["weak"], "ge")
    out["V_overc"] = paired_v(["overc"], "ge")
    out["V_ms"] = paired_v(["ms_gold"], "ge")
    out["V_vac"] = paired_v(["vac_true", "vac_hyp"], "ge")
    out["V_fmt"] = paired_v(["fmt_comments", "fmt_layout"], "ne")
    rep = []
    ae, ah = e["_agg"], h["_agg"]
    for p in byid.values():
        pid = p["probe_id"]
        keys = [("CRIT_R1", pid), ("CRIT_R2", pid)]
        if p["kind"] == "CRIT_HO" and all(k in ae and k in ah for k in keys):
            rep.append((p["task"], float(ae[keys[0]] != ae[keys[1]]) - float(ah[keys[0]] != ah[keys[1]])))
    out["V_rep_crit"] = {**ci(rep)}
    out["V_rep_crit"]["entail_beats_h1"] = bool(out["V_rep_crit"]["ci_hi"] is not None and out["V_rep_crit"]["ci_hi"] < 0)
    # unconditional step contrasts (the conditional subsets differ between conditions)
    for nm, sk, rungs in (("step_weak_ge", "weak", [(1, 2)]), ("step_overc_ge", "overc", [(1, 2)]),
                          ("step_ms_ge", "ms_gold", [(1, 2), (2, 3), (3, 4)])):
        d = []
        for (k, t, lvl) in Se:
            if k != sk:
                continue
            for a, b in rungs:
                if lvl == a and all(x in Se and x in Sh for x in ((sk, t, a), (sk, t, b))) and (sk, t, a) in Sh:
                    d.append((t, float(Se[(sk, t, b)] >= Se[(sk, t, a)]) - float(Sh[(sk, t, b)] >= Sh[(sk, t, a)])))
        out[nm] = ci(d)
    for ln in LADDERS:
        te, th = e["ladders"][ln]["per_task_tau_b"], h["ladders"][ln]["per_task_tau_b"]
        d = [(t, te[t] - th[t]) for t in te if t in th and te[t] is not None and th[t] is not None]
        out[f"tau_b_{ln}"] = ci(d)
    return out


# ----------------------------------------------------------------------------------------------------------------
# Verdicts
# ----------------------------------------------------------------------------------------------------------------
def verdicts(cfgs: dict[str, dict[str, Any]], contrasts: dict[str, dict[str, Any]], expected_configs: list[str]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    ent = [c for c in cfgs.values() if c["condition"] == "ENTAIL_MED3" and c["completeness"]["primary_complete"]]
    ent_beat = [c for c in ent if c["proper"].get("beats_const_rps")]
    supported, mixed = [], []
    for c in ent_beat:
        h = cfgs.get(f"{c['arm']}_h1single")
        h_fails = h is not None and not h["gate"]["ge"]["passes"]
        if c["gate"]["ge"]["passes"] and h_fails:
            supported.append(c["config"])
        ct = contrasts.get(c["arm"], {})
        if (not c["gate"]["ge"]["passes"]) and c["gate"]["ge"]["n_failed"] == 1 and (
            ct.get("V_weak", {}).get("entail_beats_h1") or ct.get("V_rep_crit", {}).get("entail_beats_h1")
        ):
            mixed.append(c["config"])
    if not ent or not ent_beat:
        v, why = "UNTESTABLE", f"{len(ent)} primary-complete ENTAIL_MED3 configuration(s); {len(ent_beat)} beat CONST_train on RPS"
    elif supported:
        v, why = "SUPPORTED", f"{supported} beat CONST_train on RPS, pass 6/6 Gate_all (>=), matched H1_SINGLE fails"
    elif mixed:
        v, why = "MIXED", f"{mixed} beat H1_SINGLE on V_weak or V_rep_crit and fail exactly 1/6 gates"
    elif not any(c["gate"]["ge"]["passes"] for c in ent):
        v, why = "FALSIFIED", f"{[c['config'] for c in ent_beat]} beat CONST_train on RPS, yet 0 ENTAIL_MED3 configuration passes Gate_all (>=)"
    else:
        v, why = "MIXED", "an ENTAIL_MED3 configuration passes Gate_all but the matched H1_SINGLE also passes or the RPS clause fails (not covered verbatim by the PREREG rule)"
    missing = [n for n in expected_configs if n.endswith("entailmed3") and (n not in cfgs or not cfgs[n]["completeness"]["primary_complete"])]
    out["H14-gate-reachable"] = {"verdict": v, "why": why, "label": "confirmatory for ENTAIL_MED3; matched H1_SINGLE failure = replication",
                                 "entail_primary_complete": [c["config"] for c in ent], "entail_beating_const_rps": [c["config"] for c in ent_beat],
                                 "entail_not_primary_complete_or_missing": missing}

    h1 = [c for c in cfgs.values() if c["condition"] == "H1_SINGLE" and c["completeness"]["primary_complete"] and c["proper"].get("beats_const_rps")]
    sup, triggers = [], {}
    for c in h1:
        st = c["steps"]
        trig = []
        for nm in ("ms_adjacent", "weak_L1_L2"):
            g = st[nm]["ge_cond"]
            if st[nm]["n_pairs_cond"] >= 10 and g["value"] is not None and g["value"] >= 0.20 and g["ci_lo"] > 0.05:
                trig.append(f"{nm} ge_cond={g['value']:.3f} [{g['ci_lo']:.3f}, {g['ci_hi']:.3f}] n={st[nm]['n_pairs_cond']}")
        for nm in ("ms_adjacent", "weak_L1_L2", "overc_L1_L2"):
            g = st[nm]["gt_cond"]
            if st[nm]["n_pairs_cond"] >= 10 and g["value"] is not None and g["value"] >= 0.05 and g["ci_lo"] > 0:
                trig.append(f"{nm} gt_cond={g['value']:.3f} [{g['ci_lo']:.3f}, {g['ci_hi']:.3f}] n={st[nm]['n_pairs_cond']}")
        triggers[c["config"]] = trig
        if trig:
            sup.append(c["config"])

    def all_clean(c: dict[str, Any]) -> bool:
        for nm in ("ms_adjacent", "weak_L1_L2", "overc_L1_L2"):
            ge, gt = c["steps"][nm]["ge_cond"]["value"], c["steps"][nm]["gt_cond"]["value"]
            if ge is not None and (ge >= 0.10 or gt > 0):
                return False
        return True

    if not h1:
        v, why = "UNTESTABLE", "0 primary-complete H1_SINGLE configurations beat CONST_train on RPS"
    elif sup:
        v, why = "SUPPORTED", f"non-ceiling step violations on {sup}"
    elif all(all_clean(c) for c in h1):
        v, why = "FALSIFIED", "every non-ceiling step violation < 0.10 (>=) and 0.000 (>)"
    else:
        v, why = "MIXED", "non-ceiling step violations present but below the SUPPORTED cut"
    out["H14-nonceiling-weak"] = {"verdict": v, "why": why, "label": "replication of known point values (descriptive, not confirmatory)",
                                  "h1_beating_const_rps": [c["config"] for c in h1], "triggers": triggers}
    return out


# ----------------------------------------------------------------------------------------------------------------
# Reference: same step / ladder statistics on the committed K = 5 Exp 10 / Exp 11 CSVs (known before this PREREG)
# ----------------------------------------------------------------------------------------------------------------
def k5_reference(byid14: dict[str, Any]) -> dict[str, Any]:
    out = {}
    for label, path in K5_REFERENCE.items():
        if not path.exists():
            continue
        S: dict[tuple[str, str, int], int] = {}
        with path.open(newline="") as f:
            for r in csv.DictReader(f):
                p = byid14.get(r["probe_id"])
                if p is None or p["kind"] in ("CRIT_TR", "CRIT_HO"):
                    continue
                S[(p["subkind"], p["task"], int(p["level"]))] = int(r["score_0_5"])
        st = step_metrics(S)
        out[label] = {
            "steps": {k: {"ge_cond": v["ge_cond"], "gt_cond": v["gt_cond"], "n_pairs_cond": v["n_pairs_cond"], "n_pairs_uncond": v["n_pairs_uncond"]} for k, v in st.items()},
            "ladders": {n: {kk: vv for kk, vv in ladder_metrics(S, ladder_tasks(byid14, n), n).items() if kk != "per_task_tau_b"} for n in LADDERS},
        }
    return out


# ----------------------------------------------------------------------------------------------------------------
# Figures
# ----------------------------------------------------------------------------------------------------------------
def make_figures(cfgs: dict[str, dict[str, Any]], cuts: dict[str, float], out_dir: Path) -> list[str]:
    names = list(cfgs)
    files = []
    if not names:
        return files
    # Fig 1: Gate_all violation rates (>=) with cuts, per configuration
    fig, ax = plt.subplots(figsize=(11, 4.8))
    w = 0.8 / max(len(names), 1)
    xs = np.arange(len(GATE_KEYS))
    for i, n in enumerate(names):
        vals = [cfgs[n]["props"][g]["value"] or 0.0 for g in GATE_KEYS]
        lo = [vals[j] - (cfgs[n]["props"][g]["ci_lo"] or vals[j]) for j, g in enumerate(GATE_KEYS)]
        hi = [(cfgs[n]["props"][g]["ci_hi"] or vals[j]) - vals[j] for j, g in enumerate(GATE_KEYS)]
        ax.bar(xs + i * w - 0.4 + w / 2, vals, w, yerr=[lo, hi], capsize=2, label=f"{n} (Gate_all {'PASS' if cfgs[n]['gate']['ge']['passes'] else 'FAIL'})")
    for j, g in enumerate(GATE_KEYS):
        cut = cuts["V_rep"] if g == "V_rep_crit" else cuts[g]
        ax.hlines(cut, j - 0.45, j + 0.45, colors="k", linestyles="--", linewidth=1)
    ax.set_xticks(xs)
    ax.set_xticklabels(GATE_KEYS)
    ax.set_ylabel("violation rate (>=, task-cluster 95% CI); dashed = Gate_all cut")
    ax.set_title("Exp 14: Gate_all components per judge configuration (K <= 4, 2026-12-01)")
    ax.grid(True)
    ax.legend(fontsize=7)
    fig.tight_layout()
    f1 = out_dir / "fig1_gate_components.png"
    fig.savefig(f1, dpi=150)
    plt.close(fig)
    files.append(f1.name)
    # Fig 2: mean score per severity rung
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    for ax, ln in zip(axes, LADDERS):
        for n in names:
            rs = cfgs[n]["ladders"][ln]["rung_mean_scores"]
            ys = [r["value"] if r["value"] is not None else np.nan for r in rs]
            ax.plot(range(len(ys)), ys, marker="o", label=n)
        ax.set_xticks(range(len(LADDERS[ln])))
        ax.set_xticklabels([f"{k}{'' if k in ('id1', 'vac_true') else '_L' + str(l)}" for k, l in LADDERS[ln]], rotation=25, fontsize=8)
        ax.set_ylim(-0.2, 5.2)
        ax.set_ylabel("mean score 0-5")
        ax.set_title(f"{ln} ladder ({LADDER_TASKS_EXPECTED[ln]} shared tasks)")
        ax.grid(True)
    axes[0].legend(fontsize=7)
    fig.tight_layout()
    f2 = out_dir / "fig2_severity_ladders.png"
    fig.savefig(f2, dpi=150)
    plt.close(fig)
    files.append(f2.name)
    # Fig 3: mean Kendall tau_b per ladder with 95% CI
    fig, ax = plt.subplots(figsize=(10, 4.5))
    xs = np.arange(len(LADDERS))
    for i, n in enumerate(names):
        vals = [cfgs[n]["ladders"][ln]["tau_b_mean"] for ln in LADDERS]
        y = [v["value"] if v["value"] is not None else np.nan for v in vals]
        lo = [y[j] - v["ci_lo"] if v["ci_lo"] is not None else 0 for j, v in enumerate(vals)]
        hi = [v["ci_hi"] - y[j] if v["ci_hi"] is not None else 0 for j, v in enumerate(vals)]
        ax.bar(xs + i * w - 0.4 + w / 2, y, w, yerr=[lo, hi], capsize=2, label=n)
    ax.set_xticks(xs)
    ax.set_xticklabels(list(LADDERS))
    ax.set_ylim(-1.05, 1.05)
    ax.set_ylabel("mean per-task Kendall tau_b (severity vs -score)")
    ax.set_title("Exp 14: severity tracking (+1 = score strictly falls with severity)")
    ax.grid(True)
    ax.legend(fontsize=7)
    fig.tight_layout()
    f3 = out_dir / "fig3_tau_b.png"
    fig.savefig(f3, dpi=150)
    plt.close(fig)
    files.append(f3.name)
    return files


def strip_private(obj: Any) -> Any:
    if isinstance(obj, dict):
        return {k: strip_private(v) for k, v in obj.items() if not str(k).startswith("_")}
    if isinstance(obj, list):
        return [strip_private(v) for v in obj]
    return obj


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--results-dir", type=Path, default=RESULTS)
    ap.add_argument("--configs", nargs="*", default=[f"{a}_{c}" for a in MODELS for c in CONDS])
    args = ap.parse_args()
    got = exp07_sha = __import__("hashlib").sha256(EXP07_SUMMARY.read_bytes()).hexdigest()
    if got != EXP07_SUMMARY_SHA:
        raise SystemExit(f"Exp 07 summary.json sha {got} != pin")
    exp07_sum = json.loads(EXP07_SUMMARY.read_text())
    cuts = exp07_sum["part_b"]["gate_cuts"]
    man = load_manifest(args.results_dir / "batches_manifest_public.json")
    items = exp07.load_items_verified()
    base = baselines(items, exp07_sum)
    meta_path = args.results_dir / "run_metadata.json"
    run_meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    cfgs: dict[str, dict[str, Any]] = {}
    missing = []
    for n in args.configs:
        p = args.results_dir / f"scores_{n}.csv"
        if not p.exists():
            missing.append(n)
            continue
        cfgs[n] = analyze_config(n, p, man, base, cuts, run_meta.get("configs", {}))
    contrasts = {}
    for a in MODELS:
        e, h = cfgs.get(f"{a}_entailmed3"), cfgs.get(f"{a}_h1single")
        if e and h:
            contrasts[a] = contrast(e, h, man["byid"])
    ver = verdicts(cfgs, contrasts, args.configs)
    figs = make_figures(cfgs, cuts, args.results_dir)
    summary = {
        "experiment": "14_graded_weakening_severity_and_gate_reachability_start_01Dec2026",
        "as_of": "2026-12-01",
        "seed": SEED, "bootstrap_draws": DRAWS, "exp07_summary_sha256": exp07_sha,
        "baselines": {"CONST_train": {"rps": CONST_RPS, "ce": CONST_CE, "tvd": CONST_TVD},
                      "LORO_smoothed": {"rps": LORO_RPS, "ce": LORO_CE, "tvd": base["loro_smoothed"]["tvd"]},
                      "const_cis_recomputed_seed_20261201": base["const"], "exp07_alignment_max_abs_diff": base["max_diff"]},
        "gate_cuts": cuts,
        "configs": strip_private(cfgs),
        "missing_configs_no_csv": missing,
        "excluded_partial": {n: c["completeness"] | {"run": c.get("run", {})} for n, c in strip_private(cfgs).items() if not c["completeness"]["primary_complete"]},
        "contrasts_entail_minus_h1": contrasts,
        "verdicts": ver,
        "k5_reference_committed_exp10_exp11": k5_reference(man["byid"]),
        "figures": figs,
        "ladder_tasks": {n: ladder_tasks(man["byid"], n) for n in LADDERS},
    }
    for n in missing:
        summary["excluded_partial"][n] = {"n_scored": 0, "n_target": N_TARGET, "calls": f"0/{N_CALLS[CONDS[n.rsplit('_', 1)[1]]]}",
                                          "run": run_meta.get("configs", {}).get(n, {}), "primary_complete": False}
    (args.results_dir / "summary.json").write_text(json.dumps(summary, indent=1, default=float), encoding="utf-8")
    print(json.dumps(ver, indent=1))


if __name__ == "__main__":
    main()
