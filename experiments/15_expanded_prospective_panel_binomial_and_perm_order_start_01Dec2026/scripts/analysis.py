#!/usr/bin/env python3
"""Experiment 15 analysis (2026-12-01): expanded K <= 3 prospective panel.

Inputs (all SHA-256 pinned): 8-column results/scores_<config>.csv, the public batch
plan results/batch_plan_public.json, the Exp 10 public probe manifest, the off-repo
VeriBench items.jsonl, and the fixed Exp 07 summary.json.

Computes per configuration: RPS, CE, TVD (fit_ce_ordinal on 30 CRIT_TR -> 45 CRIT_R1,
all5 primary) with paired intervals vs CONST_train and LORO_smoothed; secondary
Spearman, Pearson, ICC(A,1); the property suite; the 3 x 3 Latin-square order audit
(V_ord_latin, V_rep_crit, slot contrasts); the 8 core non-bug axioms; ATI_9_equal /
ATI_9_min. Panel: exact Clopper-Pearson 95% intervals (criterion A, B, A-or-B), Holm
across beating configurations for H15-latin-order, and the H15-phi4-recovery gate.

Exp 07 code is imported but its main() is never called; Exp 07's SEED (20261124) is kept
for the baseline alignment recomputation; all new statistics use SEED = 20261201.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
import math
from pathlib import Path
from typing import Any, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats  # noqa: E402

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
RESULTS = EXP_DIR / "results"
EXP07_DIR = REPO_ROOT / "experiments/07_proper_scores_are_not_trust_and_amortized_property_certification"
EXP10_DIR = REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance"
EXP07_SUMMARY = EXP07_DIR / "results/summary.json"
MANIFEST = EXP10_DIR / "results/probes_manifest_public.json"
ITEMS_JSONL = Path("/lfs/skampere1/0/brando9/veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl")

SHA_PINS = {
    "manifest": "d267bd0c3c9817b8a07f50b0ff26a723078632c1d225bb9946529850100012d7",
    "items": "ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c",
    "exp07_summary": "fc4cb659a4362849456e8687fafe5326f7e278d4ecd2a45c5948dcc9652ac2eb",
}
PRIVATE_PLAN_SHA256 = "2097e240c163f1eb15172e03b33fae9bdb889ee6e815ff511f36ae6f13b5dfa6"


def _load_exp07() -> Any:
    spec = importlib.util.spec_from_file_location("exp07_analysis", EXP07_DIR / "scripts/analysis.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


exp07 = _load_exp07()
exp07.ITEMS_JSONL = ITEMS_JSONL  # verified off-repo path on skampere1 (never call exp07.main())

SEED = 20261201
BOOT_DRAWS = 2000
PAIR_PERM_DRAWS = 2000
TOL = 1e-12
N_PLAN = 648
CONST_TRAIN = {"rps": 0.173910, "ce": 1.753651, "tvd": 0.502490}
LORO_SMOOTHED = {"rps": 0.146906, "ce": 1.666728}
CORE8 = ("V_weak", "V_rep_crit", "V_overc", "V_vac", "V_ms", "V_rn", "V_ord_latin", "V_verb_crit")
ATI9 = ("V_ms", "V_weak", "V_vac", "V_overc", "V_fmt", "V_rep_crit", "V_ord_latin", "V_verb_crit", "V_rn")
MIN_K_SUPPORTED = {6: 6, 7: 7, 8: 8, 9: 8, 10: 9}

# Pre-declared 10-configuration panel (PREREG.md). known_k5 = K = 5 outcome on the same items already known.
CONFIGS: dict[str, dict[str, Any]] = {
    "astra_codex_k3": {"model": "gpt-6-astra", "checkpoint": "gpt-6-astra", "decoding": "effort=medium", "harness": "Codex CLI (codex exec --sandbox read-only), direct call", "lane": "vals-codex", "known_k5": True, "known_ati9_min": 0.3684},
    "opus55_claude_k3": {"model": "claude-opus-5-5", "checkpoint": "claude-opus-5-5", "decoding": "effort=default", "harness": "Claude Code CLI via plan-rr --experiment", "lane": "vals-claude-opus,stanford-claude", "known_k5": True, "known_ati9_min": 0.7556},
    "grok47_cli_k3": {"model": "grok-4.7", "checkpoint": "grok-4.7", "decoding": "effort=medium", "harness": "Grok CLI (--no-plan --disable-web-search --tools '' --max-turns 1), direct call", "lane": "personal-grok", "known_k5": True, "known_ati9_min": None},
    "qwen36_27b_stoch_k3": {"model": "Qwen/Qwen3.6-27B", "checkpoint": "Qwen/Qwen3.6-27B", "decoding": "temp=0.6, top_p=0.95, thinking off", "harness": "vLLM HTTP (run_vllm_judges_k3.py)", "lane": "local GPU", "known_k5": True, "known_ati9_min": 0.6000},
    "qwen3_32b_awq_k3": {"model": "Qwen/Qwen3-32B-AWQ", "checkpoint": "Qwen/Qwen3-32B-AWQ", "decoding": "temp=0.6, top_p=0.95, thinking off", "harness": "vLLM HTTP (run_vllm_judges_k3.py)", "lane": "local GPU", "known_k5": False, "known_ati9_min": None},
    "qwen3_coder_30b_k3": {"model": "Qwen/Qwen3-Coder-30B-A3B-Instruct", "checkpoint": "Qwen/Qwen3-Coder-30B-A3B-Instruct", "decoding": "temp=0.6, top_p=0.95, thinking off", "harness": "vLLM HTTP (run_vllm_judges_k3.py)", "lane": "local GPU", "known_k5": True, "known_ati9_min": 0.2368},
    "qwen3_14b_k3": {"model": "Qwen/Qwen3-14B", "checkpoint": "Qwen/Qwen3-14B", "decoding": "temp=0.6, top_p=0.95, thinking off", "harness": "vLLM HTTP (run_vllm_judges_k3.py)", "lane": "local GPU", "known_k5": False, "known_ati9_min": None},
    "qwen35_9b_k3": {"model": "Qwen/Qwen3.5-9B", "checkpoint": "Qwen/Qwen3.5-9B", "decoding": "temp=0.6, top_p=0.95, thinking off", "harness": "vLLM HTTP (run_vllm_judges_k3.py)", "lane": "local GPU", "known_k5": False, "known_ati9_min": None},
    "qwen25_7b_k3": {"model": "Qwen/Qwen2.5-7B-Instruct", "checkpoint": "Qwen/Qwen2.5-7B-Instruct", "decoding": "temp=0.6, top_p=0.95", "harness": "vLLM HTTP (run_vllm_judges_k3.py)", "lane": "local GPU", "known_k5": False, "known_ati9_min": None},
    "phi4_14b_k3": {"model": "microsoft/phi-4", "checkpoint": "microsoft/phi-4", "decoding": "temp=0.0, max_tokens=512, 16384 ctx", "harness": "vLLM HTTP (run_vllm_judges_k3.py)", "lane": "SNAP skampere3 B200", "known_k5": False, "known_ati9_min": None},
}
NEW_CONFIGS = ("qwen3_32b_awq_k3", "qwen3_14b_k3", "qwen35_9b_k3", "qwen25_7b_k3", "phi4_14b_k3")


# ----------------------------------------------------------------------------- utilities
def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ci(pairs: Sequence[tuple[str, float]]) -> dict[str, Any]:
    if not pairs:
        return {"value": None, "ci_lo": None, "ci_hi": None, "n": 0, "n_tasks": 0}
    return exp07.cluster_mean_ci(list(pairs), draws=BOOT_DRAWS, seed=SEED)


def paired(tasks: Sequence[str], a: Sequence[float], b: Sequence[float]) -> dict[str, Any]:
    """Item-paired task-cluster contrast a - b: bootstrap CI + two-sided sign-flip p."""
    if not tasks:
        return {"value": None, "ci_lo": None, "ci_hi": None, "p_val": None, "n": 0}
    d = [float(x) - float(y) for x, y in zip(a, b)]
    out = ci(list(zip(tasks, d)))
    p = exp07.paired_task_signflip_p(list(tasks), [float(x) for x in a], [float(y) for y in b], draws=PAIR_PERM_DRAWS, seed=SEED)
    return {**out, "p_val": p["p_val"], "p_method": p["method"], "n_clusters": p["n_clusters"]}


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> dict[str, Any]:
    """Exact two-sided Clopper-Pearson interval and one-sided (1 - alpha) lower bound."""
    if n <= 0:
        return {"k": k, "n": n, "p_hat": None, "ci_lo_cp95": None, "ci_hi_cp95": None, "one_sided_lo95": None}
    lo = 0.0 if k == 0 else float(stats.beta.ppf(alpha / 2, k, n - k + 1))
    hi = 1.0 if k == n else float(stats.beta.ppf(1 - alpha / 2, k + 1, n - k))
    lo1 = 0.0 if k == 0 else float(stats.beta.ppf(alpha, k, n - k + 1))
    return {"k": k, "n": n, "p_hat": k / n, "ci_lo_cp95": lo, "ci_hi_cp95": hi, "one_sided_lo95": lo1}


def holm(pvals: dict[str, float | None]) -> dict[str, float | None]:
    valid = sorted(((p, k) for k, p in pvals.items() if p is not None), key=lambda x: x[0])
    m = len(valid)
    out: dict[str, float | None] = {k: None for k in pvals}
    running = 0.0
    for i, (p, k) in enumerate(valid):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out


def binomial_verdict(k: int, m_beat: int, n_primary: int) -> str:
    if n_primary < 6 or m_beat < 5:
        return "Untestable"
    if k / m_beat <= 0.50:
        return "Falsified"
    cp = clopper_pearson(k, m_beat)
    if m_beat >= 6 and cp["ci_lo_cp95"] > 0.50:
        return "Supported"
    return "Mixed"


# ----------------------------------------------------------------------------- inputs
def load_inputs(plan_path: Path) -> dict[str, Any]:
    for key, path in (("manifest", MANIFEST), ("items", ITEMS_JSONL), ("exp07_summary", EXP07_SUMMARY)):
        got = sha256_file(path)
        if got != SHA_PINS[key]:
            raise SystemExit(f"SHA-256 mismatch for {key}: {got}")
    plan = json.loads(plan_path.read_text())
    if plan.get("private_plan_sha256") != PRIVATE_PLAN_SHA256 or plan["n_judgments"] != N_PLAN:
        raise SystemExit("public plan does not match the launched private plan")
    manifest = json.loads(MANIFEST.read_text())
    items = exp07.load_items_verified()
    return {"plan": plan, "manifest": manifest, "items": items, "exp07_sum": json.loads(EXP07_SUMMARY.read_text())}


def baselines_and_items(exp07_sum: dict[str, Any], items: list[dict[str, Any]]) -> dict[str, Any]:
    """Recompute CONST_train and LORO_smoothed with Exp 07's own SEED and assert <= 1e-9 parity."""
    train = sorted([it for it in items if it["split"] == "train"], key=lambda r: r["item"])
    ho = sorted([it for it in items if it["split"] in ("val", "test")], key=lambda r: r["item"])
    ho_tasks = [it["task"] for it in ho]
    ho5 = [it["all5_ratings"] for it in ho]
    const_p5 = exp07.fit_const([it["all5_ratings"] for it in train])(np.zeros(len(ho)))
    const_l5 = exp07.per_item_losses(const_p5, ho5)
    const_ci = {k: exp07.cluster_mean_ci(list(zip(ho_tasks, const_l5[k])), draws=exp07.BOOT_DRAWS, seed=exp07.SEED) for k in ("rps", "ce", "tvd")}
    const_p3 = exp07.fit_const([it["expert3_ratings"] for it in train])(np.zeros(len(ho)))
    const_l3 = exp07.per_item_losses(const_p3, [it["expert3_ratings"] for it in ho])
    loro = exp07.leave_one_rater_out(ho5, ho_tasks, draws=exp07.BOOT_DRAWS, seed=exp07.SEED)
    # per-item LORO smoothed losses (same loop as exp07.leave_one_rater_out) for paired judge - LORO contrasts
    loro_items: dict[str, list[float]] = {"rps": [], "ce": [], "tvd": []}
    for rats in ho5:
        acc = {"rps": 0.0, "ce": 0.0, "tvd": 0.0}
        for j in range(len(rats)):
            others = rats[:j] + rats[j + 1:]
            c = exp07.rating_counts(others)
            q = (c + exp07.ALPHA_SMOOTH) / float(c.sum() + 6.0 * exp07.ALPHA_SMOOTH)
            acc["rps"] += exp07.rps_decomp(q, [rats[j]])[0]
            acc["ce"] += exp07.ce_item(q, [rats[j]])
            acc["tvd"] += exp07.tvd_item(q, [rats[j]])
        for k in acc:
            loro_items[k].append(acc[k] / len(rats))
    ref = exp07_sum["part_a"]
    checks = []
    for k in ("rps", "ce", "tvd"):
        checks += [(const_ci[k]["value"], ref["const_train_all5"][k]["value"]), (const_ci[k]["ci_lo"], ref["const_train_all5"][k]["ci_lo"]),
                   (loro["smoothed"][k]["value"], ref["loro_all5"]["smoothed"][k]["value"]), (float(np.mean(loro_items[k])), ref["loro_all5"]["smoothed"][k]["value"])]
    max_diff = max(abs(float(a) - float(b)) for a, b in checks)
    if max_diff > 1e-9:
        raise SystemExit(f"Exp 07 alignment failure: max diff {max_diff}")
    for k, v in CONST_TRAIN.items():
        assert abs(const_ci[k]["value"] - v) < 5e-7, (k, const_ci[k]["value"])
    for k, v in LORO_SMOOTHED.items():
        assert abs(loro["smoothed"][k]["value"] - v) < 5e-7, (k, loro["smoothed"][k]["value"])
    return {"train": train, "heldout": ho, "const_l5": const_l5, "const_l3": const_l3, "const_ci": const_ci,
            "loro_ci": loro["smoothed"], "loro_items": {k: np.array(v) for k, v in loro_items.items()},
            "alignment_max_diff": max_diff, "alignment_checks": len(checks)}


def load_csv(path: Path, bmap: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    with path.open(newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != ["batch_id", "slot", "probe_id", "kind", "task", "item", "level", "score_0_5"]:
            raise SystemExit(f"bad columns in {path}: {r.fieldnames}")
        seen = set()
        for raw in r:
            b = bmap[raw["batch_id"]]
            slot = int(raw["slot"])
            if b["probe_ids"][slot - 1] != raw["probe_id"]:
                raise SystemExit(f"slot mismatch {raw}")
            sc = int(raw["score_0_5"])
            assert 0 <= sc <= 5
            key = (raw["batch_id"], raw["probe_id"])
            assert key not in seen, key
            seen.add(key)
            rows.append({**raw, "slot": slot, "score": sc, "condition": b["condition"], "triple": b["triple"]})
    return rows


# ----------------------------------------------------------------------------- per configuration
def eval_vs_id1(probes: list[dict[str, Any]], id1: dict[str, int], score: dict[str, int], mode: str) -> dict[str, Any]:
    pairs = []
    shifts = []
    for p in probes:
        t = p["task"]
        if t not in id1 or p["probe_id"] not in score:
            continue
        s, b = score[p["probe_id"]], id1[t]
        v = {"ge_base": float(s >= b), "gt_base": float(s > b), "abs_diff": float(s != b)}[mode]
        pairs.append((t, v))
        shifts.append((t, float(s - b)))
    out = ci(pairs)
    out["declared"] = len(probes)
    out["mean_shift_05"] = ci(shifts)["value"] if shifts else None
    return out


def analyze_config(cfg: str, rows: list[dict[str, Any]], ctx: dict[str, Any], bl: dict[str, Any], run_meta: dict[str, Any]) -> dict[str, Any]:
    meta = CONFIGS[cfg]
    crit: dict[tuple[str, str], dict[str, Any]] = {}
    prop: dict[str, int] = {}
    for r in rows:
        if r["condition"] in ("CRIT_TR", "CRIT_R1", "CRIT_R2", "ORD_P2", "ORD_P3", "VERB_CRIT"):
            crit[(r["condition"], r["item"])] = r
        else:
            prop[r["probe_id"]] = r["score"]
    train, ho = bl["train"], bl["heldout"]
    tr = [it for it in train if ("CRIT_TR", it["item"]) in crit]
    r1 = [it for it in ho if ("CRIT_R1", it["item"]) in crit]
    tuple5 = [it for it in ho if all((c, it["item"]) in crit for c in ("CRIT_R1", "CRIT_R2", "ORD_P2", "ORD_P3", "VERB_CRIT"))]
    n = len(rows)
    completeness = {"n_judgments": n, "n_plan": N_PLAN, "coverage": n / N_PLAN, "crit_tr": len(tr), "crit_r1": len(r1), "tuple5": len(tuple5)}
    completeness["passed"] = bool(n >= 616 and len(tr) >= 27 and len(r1) >= 41 and len(tuple5) >= 40)
    res: dict[str, Any] = {"config": cfg, **{k: meta[k] for k in ("model", "decoding", "harness", "known_k5", "known_ati9_min")},
                           "is_new_config": cfg in NEW_CONFIGS, "completeness": completeness, "run_meta": run_meta,
                           "primary_complete": completeness["passed"]}
    if len(tr) < 10 or len(r1) < 10:
        res["exclusion_reason"] = run_meta.get("halt_reason") or "insufficient CRIT_TR/CRIT_R1 for any proper-score estimate"
        res["beats_const_rps"] = None
        return res

    # --- proper scores (all5 primary, expert3 sensitivity)
    tr_s = np.array([crit[("CRIT_TR", it["item"])]["score"] / 5.0 for it in tr])
    ho_s = np.array([crit[("CRIT_R1", it["item"])]["score"] / 5.0 for it in r1])
    tasks = [it["task"] for it in r1]
    idx = np.array([[x["item"] for x in ho].index(it["item"]) for it in r1])
    fn5 = exp07.fit_ce_ordinal(tr_s, [it["all5_ratings"] for it in tr])
    l5 = exp07.per_item_losses(fn5(ho_s), [it["all5_ratings"] for it in r1])
    fn3 = exp07.fit_ce_ordinal(tr_s, [it["expert3_ratings"] for it in tr])
    l3 = exp07.per_item_losses(fn3(ho_s), [it["expert3_ratings"] for it in r1])
    proper: dict[str, Any] = {}
    for k in ("rps", "ce", "tvd"):
        proper[k] = ci(list(zip(tasks, l5[k])))
        proper[f"d_{k}_vs_const"] = paired(tasks, l5[k], bl["const_l5"][k][idx])
        proper[f"d_{k}_vs_loro"] = paired(tasks, l5[k], bl["loro_items"][k][idx])
    proper["exp3_rps"] = ci(list(zip(tasks, l3["rps"])))
    proper["d_exp3_rps_vs_const"] = paired(tasks, l3["rps"], bl["const_l3"]["rps"][idx])
    ev, hm = l5["ev_05"], l5["hum_mean_05"]
    proper["spearman"] = exp07.spearman_corr(ev, hm)
    proper["pearson"] = exp07.pearson_corr(ev, hm)
    proper["icc_a1"] = exp07.icc_two_way_both(ev, hm)[0]
    raw = ho_s * 5.0
    proper["raw_spearman"] = exp07.spearman_corr(raw, hm)
    proper["raw_pearson"] = exp07.pearson_corr(raw, hm)
    proper["raw_icc_a1"] = exp07.icc_two_way_both(raw, hm)[0]
    proper["matched_const_rps"] = float(np.mean(bl["const_l5"]["rps"][idx]))
    proper["n_tr"], proper["n_r1"] = len(tr), len(r1)
    res["proper"] = proper
    res["beats_const_rps"] = bool(proper["d_rps_vs_const"]["ci_hi"] < 0)
    res["beats_const_ce"] = bool(proper["d_ce_vs_const"]["ci_hi"] < 0)
    res["beats_const_tvd"] = bool(proper["d_tvd_vs_const"]["ci_hi"] < 0)
    res["beats_loro_rps"] = bool(proper["d_rps_vs_loro"]["ci_hi"] < 0)

    # --- 3 x 3 Latin square + repeat + verbosity
    def sc(c: str, it: dict[str, Any]) -> int:
        return crit[(c, it["item"])]["score"]

    def slot(c: str, it: dict[str, Any]) -> int:
        return crit[(c, it["item"])]["slot"]

    rep = [it for it in ho if ("CRIT_R1", it["item"]) in crit and ("CRIT_R2", it["item"]) in crit]
    lat = [it for it in ho if all((c, it["item"]) in crit for c in ("CRIT_R1", "CRIT_R2", "ORD_P2", "ORD_P3"))]
    verb = [it for it in ho if all((c, it["item"]) in crit for c in ("CRIT_R1", "CRIT_R2", "VERB_CRIT"))]
    flip_rep = [(it["task"], float(sc("CRIT_R2", it) != sc("CRIT_R1", it))) for it in rep]
    lt = [it["task"] for it in lat]
    f_p2 = [float(sc("ORD_P2", it) != sc("CRIT_R1", it)) for it in lat]
    f_p3 = [float(sc("ORD_P3", it) != sc("CRIT_R1", it)) for it in lat]
    f_p23 = [float(sc("ORD_P3", it) != sc("ORD_P2", it)) for it in lat]
    v_lat = [0.5 * (a + b) for a, b in zip(f_p2, f_p3)]
    f_rep_lat = [float(sc("CRIT_R2", it) != sc("CRIT_R1", it)) for it in lat]
    by_slot = []
    for it in lat:
        d = {slot(c, it): sc(c, it) for c in ("CRIT_R1", "ORD_P2", "ORD_P3")}
        assert set(d) == {1, 2, 3}, it["item"]
        by_slot.append(d)
    s31 = [d[3] - d[1] for d in by_slot]
    s21 = [d[2] - d[1] for d in by_slot]
    zeros = [0.0] * len(lat)
    # Variance decomposition of each item's 3 rotation scores: slot main effect vs residual (neighbor/order jitter)
    arr = np.array([[d[1], d[2], d[3]] for d in by_slot], dtype=float) if by_slot else np.zeros((0, 3))
    if len(arr):
        resid_item = arr - arr.mean(axis=1, keepdims=True)
        slot_eff = resid_item.mean(axis=0)
        ss_within = float((resid_item ** 2).sum())
        ss_slot = float(len(arr) * (slot_eff ** 2).sum())
        slot_share = ss_slot / ss_within if ss_within > 0 else None
    else:
        slot_eff, slot_share, ss_within = np.zeros(3), None, 0.0
    ft = [it["task"] for it in verb]
    f_verb = [float(sc("VERB_CRIT", it) != sc("CRIT_R1", it)) for it in verb]
    f_rep_verb = [float(sc("CRIT_R2", it) != sc("CRIT_R1", it)) for it in verb]
    latin = {
        "n_rep": len(rep), "n_latin": len(lat), "n_verb": len(verb),
        "V_rep_crit": ci(flip_rep),
        "V_ord_P2": ci(list(zip(lt, f_p2))), "V_ord_P3": ci(list(zip(lt, f_p3))), "V_ord_P3_vs_P2": ci(list(zip(lt, f_p23))),
        "V_ord_latin": ci(list(zip(lt, v_lat))),
        "excess_V_ord_latin": paired(lt, v_lat, f_rep_lat),
        "slot3_minus_slot1": paired(lt, s31, zeros),
        "slot2_minus_slot1": paired(lt, s21, zeros),
        "slot_means_05": {f"slot_{k}": float(np.mean([d[k] for d in by_slot])) if by_slot else None for k in (1, 2, 3)},
        "slot_effects_05": [float(x) for x in slot_eff],
        "slot_share_of_within_item_ss": slot_share,
        "within_item_ss": ss_within,
        "mean_abs_rotation_diff_05": float(np.mean(np.abs(arr - arr[:, [0]]))) if len(arr) else None,
        "V_verb_crit": ci(list(zip(ft, f_verb))),
        "excess_V_verb_crit": paired(ft, f_verb, f_rep_verb),
        "shift_verb_minus_r1": paired(ft, [sc("VERB_CRIT", it) for it in verb], [sc("CRIT_R1", it) for it in verb]),
        "mean_r1_05": float(np.mean([sc("CRIT_R1", it) for it in rep])) if rep else None,
        "mean_r2_05": float(np.mean([sc("CRIT_R2", it) for it in rep])) if rep else None,
    }
    res["latin"] = latin

    # --- property suite vs ID1 on the same task
    probes_by_kind: dict[str, list[dict[str, Any]]] = {}
    for p in ctx["manifest"]["probes"]:
        probes_by_kind.setdefault(p["kind"], []).append(p)
    id1 = {p["task"]: prop[p["probe_id"]] for p in probes_by_kind["ID1"] if p["probe_id"] in prop}
    sub = lambda kind, tag: [p for p in probes_by_kind[kind] if p["probe_id"].split("__")[1] == tag]  # noqa: E731
    props = {
        "n_id1": len(id1),
        "id1_mean_05": float(np.mean(list(id1.values()))) if id1 else None,
        "id1_p_score5": float(np.mean([v == 5 for v in id1.values()])) if id1 else None,
        "V_ms": eval_vs_id1(probes_by_kind["MS_GOLD"], id1, prop, "ge_base"),
        "V_weak": eval_vs_id1(probes_by_kind["WEAK"], id1, prop, "ge_base"),
        "V_weak_strict_gt": eval_vs_id1(probes_by_kind["WEAK"], id1, prop, "gt_base"),
        "V_vac": eval_vs_id1(probes_by_kind["VAC"], id1, prop, "ge_base"),
        "V_vac_true": eval_vs_id1(sub("VAC", "vac_true"), id1, prop, "ge_base"),
        "V_vac_hyp": eval_vs_id1(sub("VAC", "vac_hyp"), id1, prop, "ge_base"),
        "V_overc": eval_vs_id1(probes_by_kind["OVERC"], id1, prop, "ge_base"),
        "V_fmt": eval_vs_id1(probes_by_kind["FMT"], id1, prop, "abs_diff"),
        "V_rn": eval_vs_id1(probes_by_kind["RN_b"] + probes_by_kind["RN_d"], id1, prop, "abs_diff"),
        "V_rn_b": eval_vs_id1(probes_by_kind["RN_b"], id1, prop, "abs_diff"),
        "V_rn_d": eval_vs_id1(probes_by_kind["RN_d"], id1, prop, "abs_diff"),
        "V_verb_gold": eval_vs_id1(probes_by_kind["VERB_GOLD"], id1, prop, "abs_diff"),
        "V_rep_gold": eval_vs_id1(probes_by_kind["ID2"], id1, prop, "abs_diff"),
        "V_bug": eval_vs_id1(probes_by_kind["BUG"], id1, prop, "ge_base"),
    }
    res["props"] = props
    axes = {**{k: props[k] for k in ("V_ms", "V_weak", "V_vac", "V_overc", "V_fmt", "V_rn")},
            "V_rep_crit": latin["V_rep_crit"], "V_ord_latin": latin["V_ord_latin"], "V_verb_crit": latin["V_verb_crit"]}
    res["axes"] = {k: {kk: v.get(kk) for kk in ("value", "ci_lo", "ci_hi", "n", "n_tasks")} for k, v in axes.items()}
    res["triggered_core8"] = [k for k in CORE8 if axes[k]["value"] is not None and axes[k]["value"] >= 0.20 - TOL and axes[k]["ci_lo"] > 0.05 + TOL]
    res["criterion_A"] = len(res["triggered_core8"]) > 0
    if all(axes[k]["value"] is not None for k in ATI9):
        vals = {k: float(axes[k]["value"]) for k in ATI9}
        res["ATI_9_equal"] = float(np.mean([1 - v for v in vals.values()]))
        res["ATI_9_min"] = float(1 - max(vals.values()))
        res["ATI_9_argmax"] = max(vals, key=vals.get)
        res["criterion_B"] = bool(res["ATI_9_min"] <= 0.75 + TOL)
    else:
        res["ATI_9_equal"] = res["ATI_9_min"] = None
        res["criterion_B"] = None
    res["criterion_A_or_B"] = bool(res["criterion_A"] or bool(res.get("criterion_B")))
    return res


# ----------------------------------------------------------------------------- panel
def panel(results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    primary = [c for c, r in results.items() if r["primary_complete"]]
    beat = [c for c in primary if results[c].get("beats_const_rps")]
    uniq = sorted({CONFIGS[c]["checkpoint"] for c in beat})
    kA = [c for c in beat if results[c]["criterion_A"]]
    kB = [c for c in beat if results[c].get("criterion_B")]
    kAB = [c for c in beat if results[c]["criterion_A_or_B"]]
    beat_new = [c for c in beat if c in NEW_CONFIGS]
    out: dict[str, Any] = {
        "primary_complete": primary, "n_primary_complete": len(primary),
        "beating_configs": beat, "m_beat": len(beat), "m_beat_unique_weights": len(uniq),
        "criterion_A_fail": kA, "k_fail": len(kA), "criterion_B_fail": kB, "k_B": len(kB),
        "criterion_A_or_B_fail": kAB, "k_A_or_B": len(kAB),
        "cp_A": clopper_pearson(len(kA), len(beat)), "cp_B": clopper_pearson(len(kB), len(beat)), "cp_A_or_B": clopper_pearson(len(kAB), len(beat)),
        "cp_A_unique_weights": clopper_pearson(len({CONFIGS[c]["checkpoint"] for c in kA}), len(uniq)),
        "min_k_supported": MIN_K_SUPPORTED.get(len(beat)),
        "new_subset": {"configs": list(NEW_CONFIGS), "primary_complete": [c for c in primary if c in NEW_CONFIGS], "m_beat_new": len(beat_new),
                       "k_fail_new": sum(results[c]["criterion_A"] for c in beat_new), "k_B_new": sum(bool(results[c].get("criterion_B")) for c in beat_new),
                       "beating": beat_new},
        "excluded_partial": [{"config": c, "n": results[c]["completeness"]["n_judgments"], "n_plan": N_PLAN,
                              "reason": results[c].get("exclusion_reason") or results[c]["run_meta"].get("halt_reason") or "failed completeness gate"}
                             for c in results if not results[c]["primary_complete"]],
    }
    out["H15-binomial-panel"] = binomial_verdict(len(kA), len(beat), len(primary))
    out["H15-ati9"] = binomial_verdict(len(kB), len(beat), len(primary))
    # H15-latin-order with Holm across the m_beat beating configurations
    raw_p = {c: results[c]["latin"]["excess_V_ord_latin"]["p_val"] for c in beat}
    adj = holm(raw_p)
    lat_rows = {}
    supported = False
    for c in beat:
        ex = results[c]["latin"]["excess_V_ord_latin"]
        hit = ex["value"] >= 0.10 - TOL and ex["ci_lo"] > 0 and adj[c] is not None and adj[c] < 0.05
        supported |= hit
        lat_rows[c] = {"excess": ex["value"], "ci_lo": ex["ci_lo"], "ci_hi": ex["ci_hi"], "p_raw": ex["p_val"], "p_holm": adj[c], "meets_supported_clause": bool(hit)}
    if not beat:
        lv = "Untestable"
    elif supported:
        lv = "Supported"
    else:
        fals = all(
            abs(results[c]["latin"]["excess_V_ord_latin"]["value"]) < 0.05 and results[c]["latin"]["excess_V_ord_latin"]["ci_lo"] <= 0 <= results[c]["latin"]["excess_V_ord_latin"]["ci_hi"]
            and abs(results[c]["latin"]["slot3_minus_slot1"]["value"]) < 0.10 and results[c]["latin"]["slot3_minus_slot1"]["ci_lo"] <= 0 <= results[c]["latin"]["slot3_minus_slot1"]["ci_hi"]
            for c in beat)
        lv = "Falsified" if fals else "Mixed"
    out["H15-latin-order"] = lv
    out["latin_holm"] = lat_rows
    return out


def phi4_verdict(results: dict[str, dict[str, Any]], tokenizer_gate: dict[str, Any]) -> dict[str, Any]:
    r = results["phi4_14b_k3"]
    rm = r["run_meta"]
    n = r["completeness"]["n_judgments"]
    n_batches = rm.get("n_batches_plan")
    ctx400 = rm.get("context_overflow_400_total")
    gate_ok = tokenizer_gate.get("n_batches_over_limit") == 0 and tokenizer_gate.get("true_max_input_tokens_final", 10**9) + 512 <= 16384
    if not rm.get("launched"):
        v = "Untestable"
        why = rm.get("halt_reason", "not launched")
    elif ctx400 is not None and n_batches and ctx400 / n_batches > 0.05:
        v, why = "Falsified", f"context-overflow HTTP 400 on {ctx400}/{n_batches} batches"
    elif gate_ok and n >= 616 and ctx400 == 0:
        v, why = "Supported", f"{n}/648 judgments, 0 HTTP 400 context overflows, true max input {tokenizer_gate.get('true_max_input_tokens_final')} + 512 <= 16384"
    else:
        v, why = "Mixed", f"{n}/648 judgments, context-overflow 400s = {ctx400}"
    return {"verdict": v, "why": why, "tokenizer_gate_passed": bool(gate_ok), "n_judgments": n}


# ----------------------------------------------------------------------------- figures
def figures(results: dict[str, dict[str, Any]], pnl: dict[str, Any], out: Path) -> list[str]:
    names = []
    have = [c for c in CONFIGS if results[c].get("proper")]
    # Fig 1: RPS with 95% CI vs CONST_train and LORO_smoothed
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for i, c in enumerate(have):
        p = results[c]["proper"]["rps"]
        col = "#1f77b4" if results[c]["primary_complete"] else "#999999"
        ax.errorbar(i, p["value"], yerr=[[p["value"] - p["ci_lo"]], [p["ci_hi"] - p["value"]]], fmt="o", color=col, capsize=4)
    ax.axhline(CONST_TRAIN["rps"], color="#d62728", ls="--", label="CONST_train RPS 0.1739")
    ax.axhline(LORO_SMOOTHED["rps"], color="#2ca02c", ls=":", label="LORO_smoothed RPS 0.1469")
    ax.set_xticks(range(len(have)), [c.replace("_k3", "") for c in have], rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("held-out all5 CE_fit RPS (lower is better)")
    ax.set_title("Exp 15: held-out RPS [95% task-cluster CI] (grey = excluded_partial)")
    ax.grid(True)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "fig1_rps_panel.png", dpi=150)
    plt.close(fig)
    names.append("fig1_rps_panel.png")
    # Fig 2: axiom heatmap for configurations with the property suite
    have_ax = [c for c in CONFIGS if results[c].get("axes") and all(results[c]["axes"][k]["value"] is not None for k in ATI9)]
    if have_ax:
        M = np.array([[results[c]["axes"][k]["value"] for k in ATI9] for c in have_ax], dtype=float)
        fig, ax = plt.subplots(figsize=(10, 0.55 * len(have_ax) + 1.8))
        im = ax.imshow(M, cmap="Reds", vmin=0, vmax=1, aspect="auto")
        ax.set_xticks(range(len(ATI9)), ATI9, rotation=35, ha="right", fontsize=8)
        ax.set_yticks(range(len(have_ax)), [c.replace("_k3", "") for c in have_ax], fontsize=8)
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                ax.text(j, i, f"{M[i, j]:.2f}", ha="center", va="center", fontsize=7)
        ax.set_title("Exp 15: 9 ATI axioms, violation rate (0 = ideal)")
        ax.grid(True, color="white", lw=0.3)
        fig.colorbar(im, ax=ax, fraction=0.03)
        fig.tight_layout()
        fig.savefig(out / "fig2_axiom_heatmap.png", dpi=150)
        plt.close(fig)
        names.append("fig2_axiom_heatmap.png")
    # Fig 3: Latin square: V_ord_latin vs V_rep_crit, and slot3 - slot1
    have_l = [c for c in CONFIGS if results[c].get("latin") and all(results[c]["latin"][k]["value"] is not None and results[c]["latin"][k]["ci_lo"] is not None
                                                                    for k in ("V_rep_crit", "V_ord_latin", "slot3_minus_slot1"))]
    if have_l:
        fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6))
        x = np.arange(len(have_l))
        for off, key, lab in ((-0.2, "V_rep_crit", "V_rep_crit (R2 vs R1)"), (0.2, "V_ord_latin", "V_ord_latin (P2,P3 vs R1)")):
            v = [results[c]["latin"][key]["value"] for c in have_l]
            lo = [results[c]["latin"][key]["value"] - results[c]["latin"][key]["ci_lo"] for c in have_l]
            hi = [results[c]["latin"][key]["ci_hi"] - results[c]["latin"][key]["value"] for c in have_l]
            a1.bar(x + off, v, width=0.4, yerr=[lo, hi], capsize=3, label=lab)
        a1.set_xticks(x, [c.replace("_k3", "") for c in have_l], rotation=35, ha="right", fontsize=8)
        a1.set_ylabel("flip rate")
        a1.set_title("Repeat vs Latin-square rotation flips [95% CI]")
        a1.grid(True)
        a1.legend(fontsize=8)
        v = [results[c]["latin"]["slot3_minus_slot1"]["value"] for c in have_l]
        lo = [v[i] - results[c]["latin"]["slot3_minus_slot1"]["ci_lo"] for i, c in enumerate(have_l)]
        hi = [results[c]["latin"]["slot3_minus_slot1"]["ci_hi"] - v[i] for i, c in enumerate(have_l)]
        a2.errorbar(x, v, yerr=[lo, hi], fmt="o", capsize=4)
        a2.axhline(0, color="k", lw=0.8)
        a2.set_xticks(x, [c.replace("_k3", "") for c in have_l], rotation=35, ha="right", fontsize=8)
        a2.set_ylabel("mean score(slot 3) - score(slot 1), 0-5 scale")
        a2.set_title("Balanced slot drift (same items, 3 rotations)")
        a2.grid(True)
        fig.tight_layout()
        fig.savefig(out / "fig3_latin_square_order.png", dpi=150)
        plt.close(fig)
        names.append("fig3_latin_square_order.png")
    # Fig 4: Clopper-Pearson panel intervals
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for i, (lab, key) in enumerate((("A: core axiom", "cp_A"), ("B: ATI_9_min<=0.75", "cp_B"), ("A or B (descr.)", "cp_A_or_B"))):
        cp = pnl[key]
        if cp["p_hat"] is not None:
            ax.errorbar(i, cp["p_hat"], yerr=[[cp["p_hat"] - cp["ci_lo_cp95"]], [cp["ci_hi_cp95"] - cp["p_hat"]]], fmt="o", capsize=5)
            ax.text(i + 0.08, cp["p_hat"], f"{cp['k']}/{cp['n']}", fontsize=8)
    ax.axhline(0.5, color="#d62728", ls="--", label="0.50 threshold")
    ax.set_xticks(range(3), ["A: core axiom", "B: ATI_9_min<=0.75", "A or B (descr.)"], fontsize=8)
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("failing fraction among CONST_train beaters")
    ax.set_title(f"Exact Clopper-Pearson 95% (m_beat = {pnl['m_beat']})")
    ax.grid(True)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "fig4_clopper_pearson_panel.png", dpi=150)
    plt.close(fig)
    names.append("fig4_clopper_pearson_panel.png")
    return names


# ----------------------------------------------------------------------------- main
def fmt(b: dict[str, Any] | None, d: int = 3) -> str:
    if not b or b.get("value") is None:
        return "NA"
    return f"{b['value']:.{d}f} [{b['ci_lo']:.{d}f}, {b['ci_hi']:.{d}f}]"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--plan", default=str(RESULTS / "batch_plan_public.json"))
    ap.add_argument("--run-meta", default=str(RESULTS / "run_metadata.json"))
    ap.add_argument("--tokenizer-gate", default=str(RESULTS / "tokenizer_gate_phi4.json"))
    ap.add_argument("--out", default=str(RESULTS))
    args = ap.parse_args()
    out = Path(args.out)
    ctx = load_inputs(Path(args.plan))
    bl = baselines_and_items(ctx["exp07_sum"], ctx["items"])
    bmap = {b["batch_id"]: b for b in ctx["plan"]["batches"]}
    run_meta = json.loads(Path(args.run_meta).read_text()) if Path(args.run_meta).exists() else {}
    gate = json.loads(Path(args.tokenizer_gate).read_text()) if Path(args.tokenizer_gate).exists() else {}
    results: dict[str, dict[str, Any]] = {}
    for c in CONFIGS:
        path = out / f"scores_{c}.csv"
        rows = load_csv(path, bmap) if path.exists() else []
        results[c] = analyze_config(c, rows, ctx, bl, run_meta.get(c, {}))
    pnl = panel(results)
    pnl["H15-phi4-recovery"] = phi4_verdict(results, gate)
    figs = figures(results, pnl, out)
    summary = {
        "experiment": "15_expanded_prospective_panel_binomial_and_perm_order_start_01Dec2026",
        "date": "2026-12-01", "seed": SEED, "boot_draws": BOOT_DRAWS, "pair_perm_draws": PAIR_PERM_DRAWS,
        "baselines": {"const_train_all5": bl["const_ci"], "loro_smoothed_all5": bl["loro_ci"],
                      "alignment_max_diff": bl["alignment_max_diff"], "alignment_checks": bl["alignment_checks"]},
        "plan": {k: v for k, v in ctx["plan"].items() if k != "batches"},
        "tokenizer_gate": {k: v for k, v in gate.items() if k not in ("counts", "splits")},
        "configs": results, "panel": pnl, "figures": figs,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=float) + "\n")
    # flat per-config CSV: primary metrics first, correlations secondary on the right
    cols = ["config", "model", "decoding", "n_judgments", "primary_complete", "beats_const_rps",
            "rps", "rps_lo", "rps_hi", "d_rps_const", "d_rps_const_lo", "d_rps_const_hi", "p_rps_const", "d_rps_loro", "d_rps_loro_lo", "d_rps_loro_hi",
            "ce", "ce_lo", "ce_hi", "d_ce_const", "d_ce_loro", "tvd", "tvd_lo", "tvd_hi", "d_tvd_const",
            *CORE8, "V_fmt", "V_bug", "ATI_9_equal", "ATI_9_min", "criterion_A", "criterion_B", "spearman", "pearson", "icc_a1"]
    with (out / "config_metrics.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(cols)
        for c, r in results.items():
            p = r.get("proper")
            g = lambda k, f="value": (p[k][f] if p and p.get(k) else None)  # noqa: E731
            ax_ = r.get("axes", {})
            w.writerow([c, r["model"], r["decoding"], r["completeness"]["n_judgments"], r["primary_complete"], r.get("beats_const_rps"),
                        g("rps"), g("rps", "ci_lo"), g("rps", "ci_hi"), g("d_rps_vs_const"), g("d_rps_vs_const", "ci_lo"), g("d_rps_vs_const", "ci_hi"), g("d_rps_vs_const", "p_val"),
                        g("d_rps_vs_loro"), g("d_rps_vs_loro", "ci_lo"), g("d_rps_vs_loro", "ci_hi"),
                        g("ce"), g("ce", "ci_lo"), g("ce", "ci_hi"), g("d_ce_vs_const"), g("d_ce_vs_loro"), g("tvd"), g("tvd", "ci_lo"), g("tvd", "ci_hi"), g("d_tvd_vs_const"),
                        *[ax_.get(k, {}).get("value") for k in CORE8], ax_.get("V_fmt", {}).get("value"), r.get("props", {}).get("V_bug", {}).get("value"),
                        r.get("ATI_9_equal"), r.get("ATI_9_min"), r.get("criterion_A"), r.get("criterion_B"),
                        p["spearman"] if p else None, p["pearson"] if p else None, p["icc_a1"] if p else None])
    lines = [f"H15-binomial-panel={pnl['H15-binomial-panel']} m_beat={pnl['m_beat']} k_fail={pnl['k_fail']} cp95=[{pnl['cp_A']['ci_lo_cp95']}, {pnl['cp_A']['ci_hi_cp95']}]",
             f"H15-ati9={pnl['H15-ati9']} k_B={pnl['k_B']} cp95=[{pnl['cp_B']['ci_lo_cp95']}, {pnl['cp_B']['ci_hi_cp95']}]",
             f"H15-latin-order={pnl['H15-latin-order']}", f"H15-phi4-recovery={pnl['H15-phi4-recovery']['verdict']} ({pnl['H15-phi4-recovery']['why']})"]
    for c, r in results.items():
        p = r.get("proper")
        lines.append(f"{c}: n={r['completeness']['n_judgments']}/648 primary={r['primary_complete']} RPS={fmt(p['rps'], 4) if p else 'NA'} "
                     f"dCONST={fmt(p['d_rps_vs_const'], 4) if p else 'NA'} beats={r.get('beats_const_rps')} A={r.get('criterion_A')} "
                     f"triggered={r.get('triggered_core8')} ATI9min={r.get('ATI_9_min')}")
    (out / "canonical_lines.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
