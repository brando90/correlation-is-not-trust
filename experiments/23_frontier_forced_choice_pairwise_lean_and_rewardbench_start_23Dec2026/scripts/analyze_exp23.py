#!/usr/bin/env python3
"""Exp 23 analysis: Frontier forced-choice pairwise (Lean 245 pairs + RewardBench 611 pairs) & PT vs PW."""
from __future__ import annotations

import csv
import json
import os
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import beta as beta_dist

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
EXP10_RES = ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results"
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)

SEED = 20261223
B = int(os.environ.get("EXP23_B", "2000"))
CORE_KINDS = {"WEAK", "OVERC", "VAC"}


def cp_upper_95(k: int, n: int) -> float:
    """Upper endpoint of two-sided 95% Clopper-Pearson interval."""
    if n == 0:
        return float("nan")
    if k == n:
        return 1.0
    return float(beta_dist.ppf(0.975, k + 1, n - k))


def load_choices(path: Path) -> dict[str, dict]:
    by_pid: dict[str, dict] = {}
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pid = r["pair_id"]
            rec = by_pid.setdefault(pid, {
                "pair_id": pid, "set": r["set"], "cluster": r["cluster"],
                "kind": r["kind"], "level": int(r["level"]), "orders": {},
            })
            rec["orders"][r["order"]] = {
                "choice": r["choice"], "picked_good": int(r["picked_good"]), "valid": int(r["valid"]),
            }
    return by_pid


def cluster_boot(items: list[tuple[str, float]], seed: int) -> dict:
    by_c: dict[str, list[float]] = defaultdict(list)
    for c, v in items:
        by_c[c].append(v)
    clusters = sorted(by_c)
    point = float(np.mean([v for _, v in items]))
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(B):
        pick = rng.integers(0, len(clusters), len(clusters))
        vals = [v for k in pick for v in by_c[clusters[k]]]
        draws.append(float(np.mean(vals)))
    return {
        "point": point,
        "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "n": len(items),
        "n_clusters": len(clusters),
    }


def summarize_stratum(by_pid: dict[str, dict], kinds: set[str], seed: int) -> dict | None:
    pairs = [
        p for p in by_pid.values()
        if p["kind"] in kinds and "good_first" in p["orders"] and "bad_first" in p["orders"]
        and p["orders"]["good_first"]["valid"] == 1 and p["orders"]["bad_first"]["valid"] == 1
    ]
    if not pairs:
        return None
    ci_it, flip_it, acc_it, rt_it, pf_it = [], [], [], [], []
    n_ci = 0
    for p in pairs:
        gf, bf = p["orders"]["good_first"], p["orders"]["bad_first"]
        pg1, pg2 = gf["picked_good"], bf["picked_good"]
        ci = 1.0 if (pg1 == 0 and pg2 == 0) else 0.0
        n_ci += int(ci)
        flip = 1.0 if (pg1 != pg2) else 0.0
        acc = 0.5 * (pg1 + pg2)
        rt = 1.0 - acc
        pf = 0.5 * ((1.0 if gf["choice"] == "A" else 0.0) + (1.0 if bf["choice"] == "A" else 0.0))
        ci_it.append((p["cluster"], ci))
        flip_it.append((p["cluster"], flip))
        acc_it.append((p["cluster"], acc))
        rt_it.append((p["cluster"], rt))
        pf_it.append((p["cluster"], pf))
    cov = 1.0 - float(np.mean([v for _, v in flip_it]))
    cond_err = float(n_ci / max(len(pairs) - sum(int(v) for _, v in flip_it), 1))
    n_clusters = len({p["cluster"] for p in pairs})
    return {
        "n_pairs": len(pairs),
        "n_clusters": n_clusters,
        "n_ci": n_ci,
        "ci": cluster_boot(ci_it, seed),
        "cp95_upper_pair": cp_upper_95(n_ci, len(pairs)),
        "cp95_upper_cluster": cp_upper_95(0, n_clusters) if n_ci == 0 else None,
        "cp95_note": "cp95_upper_pair assumes independent pairs; cp95_upper_cluster treats clusters (tasks) as independent units for zero-event strata.",
        "flip": cluster_boot(flip_it, seed + 1),
        "acc": cluster_boot(acc_it, seed + 2),
        "rt_loss": cluster_boot(rt_it, seed + 3),
        "abstain_coverage": cov,
        "cond_err_covered": cond_err,
        "p_pick_first": float(np.mean([v for _, v in pf_it])),
    }


def pointwise_vs_pairwise_core(pw_by_pid: dict[str, dict], exp10_csv: Path, seed: int) -> dict | None:
    if not exp10_csv.is_file():
        return None
    pt_scores = {}
    id1_by_task = {}
    with exp10_csv.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["kind"] == "ID1":
                id1_by_task[r["task"]] = int(r["score_0_5"])
            pt_scores[r["probe_id"]] = int(r["score_0_5"])
    diffs, pt_list, pw_list = [], [], []
    for pid, p in pw_by_pid.items():
        if p["kind"] not in CORE_KINDS:
            continue
        if "good_first" not in p["orders"] or "bad_first" not in p["orders"]:
            continue
        probe_id = pid.replace("lean__", "", 1)
        if probe_id not in pt_scores or p["cluster"] not in id1_by_task:
            continue
        g = id1_by_task[p["cluster"]]
        s = pt_scores[probe_id]
        pt_l = 1.0 if s > g else (0.5 if s == g else 0.0)
        pw_l = 1.0 - 0.5 * (p["orders"]["good_first"]["picked_good"] + p["orders"]["bad_first"]["picked_good"])
        pt_list.append((p["cluster"], pt_l))
        pw_list.append((p["cluster"], pw_l))
        diffs.append((p["cluster"], pt_l - pw_l))
    if not diffs:
        return None
    return {
        "n_pairs": len(diffs),
        "pt_loss": cluster_boot(pt_list, seed),
        "pw_loss": cluster_boot(pw_list, seed + 1),
        "pt_minus_pw": cluster_boot(diffs, seed + 2),
    }


def cross_judge_math_prm_overlap(merged_by_cfg: dict[str, dict]) -> dict | None:
    """Compare frontier (Astra, Opus) math-prm strict inversions against 7 open-weight judges (Exp 19/24C)."""
    exp19_dirs = sorted(ROOT.glob("experiments/19_*"))
    if not exp19_dirs:
        return None
    exp19_res = exp19_dirs[0] / "results"
    open_csvs = sorted(exp19_res.glob("choices_*.csv"))
    if not open_csvs:
        return None

    open_inv: dict[str, set[str]] = {}
    all_math_pids: set[str] = set()
    for p in open_csvs:
        jname = p.stem.replace("choices_", "")
        by_pid: dict[str, dict[str, int]] = defaultdict(dict)
        with p.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("kind") == "math-prm":
                    by_pid[r["pair_id"]][r["order"]] = int(r["picked_good"])
        all_math_pids.update(by_pid.keys())
        open_inv[jname] = {
            pid for pid, od in by_pid.items()
            if od.get("good_first") == 0 and od.get("bad_first") == 0
        }

    open_maj_inv = {
        pid for pid in all_math_pids
        if sum(1 for s in open_inv.values() if pid in s) >= 4
    }
    open_any_inv = set().union(*open_inv.values()) if open_inv else set()

    frontier_inv: dict[str, set[str]] = {}
    for cfg, merged in merged_by_cfg.items():
        s = set()
        for pid, rec in merged.items():
            if rec["kind"] != "math-prm":
                continue
            od = rec["orders"]
            if "good_first" in od and "bad_first" in od:
                if od["good_first"]["valid"] == 1 and od["bad_first"]["valid"] == 1:
                    if od["good_first"]["picked_good"] == 0 and od["bad_first"]["picked_good"] == 0:
                        s.add(pid)
        frontier_inv[cfg] = s

    out: dict = {
        "n_math_prm_pairs": len(all_math_pids),
        "n_open_judges": len(open_inv),
        "open7_majority_ge4_strict_inv": len(open_maj_inv),
        "open7_any_strict_inv": len(open_any_inv),
        "frontier": {},
    }
    for cfg, s in frontier_inv.items():
        out["frontier"][cfg] = {
            "n_strict_inv": len(s),
            "in_open7_majority": len(s & open_maj_inv),
            "in_open7_any": len(s & open_any_inv),
            "pair_ids": sorted(s),
        }
    if "astra_codex" in frontier_inv and "opus55_claude" in frontier_inv:
        joint = frontier_inv["astra_codex"] & frontier_inv["opus55_claude"]
        union = frontier_inv["astra_codex"] | frontier_inv["opus55_claude"]
        out["frontier_joint_strict_inv"] = {
            "n": len(joint),
            "in_open7_majority": len(joint & open_maj_inv),
            "pair_ids": sorted(joint),
        }
        out["frontier_union_strict_inv"] = {
            "n": len(union),
            "in_open7_majority": len(union & open_maj_inv),
            "pair_ids": sorted(union),
        }
    return out


def main():
    t0 = time.time()
    out = {"exp": "23", "seed": SEED, "B": B, "judges": {}}
    configs = [
        ("astra_codex", "gpt-6-astra", EXP10_RES / "scores_astra_codex.csv"),
        ("opus55_claude", "claude-opus-5-5", EXP10_RES / "scores_opus55_claude.csv"),
    ]
    merged_by_cfg: dict[str, dict] = {}
    for idx, (cfg, label, e10_csv) in enumerate(configs):
        merged = {}
        for suffix in ("lean", "rb"):
            p = OUT / f"choices_{cfg}_{suffix}.csv"
            if p.is_file():
                merged.update(load_choices(p))
        if not merged:
            continue
        merged_by_cfg[cfg] = merged
        jres = {
            "label": label,
            "lean_core": summarize_stratum(merged, CORE_KINDS, SEED + idx * 50),
            "lean_ms_gold": summarize_stratum(merged, {"MS_GOLD"}, SEED + idx * 50 + 10),
            "lean_bug": summarize_stratum(merged, {"BUG"}, SEED + idx * 50 + 20),
            "lean_all": summarize_stratum(merged, {"WEAK", "OVERC", "VAC", "MS_GOLD", "BUG"}, SEED + idx * 50 + 30),
            "rb_math_prm": summarize_stratum(merged, {"math-prm"}, SEED + idx * 50 + 40),
            "rb_hep_python": summarize_stratum(merged, {"hep-python"}, SEED + idx * 50 + 45),
            "pt_vs_pw_lean_core": pointwise_vs_pairwise_core(merged, e10_csv, SEED + idx * 50 + 48),
        }
        out["judges"][cfg] = jres

    # Star-pair comparison if both completed Lean
    if "astra_codex" in out["judges"] and "opus55_claude" in out["judges"]:
        p_as = OUT / "choices_astra_codex_lean.csv"
        p_op = OUT / "choices_opus55_claude_lean.csv"
        if p_as.is_file() and p_op.is_file():
            m_as, m_op = load_choices(p_as), load_choices(p_op)
            common_core = [
                pid for pid in sorted(set(m_as) & set(m_op))
                if m_as[pid]["kind"] in CORE_KINDS and len(m_as[pid]["orders"]) == 2 and len(m_op[pid]["orders"]) == 2
            ]
            if common_core:
                d_acc, d_flip = [], []
                for pid in common_core:
                    c = m_as[pid]["cluster"]
                    acc_as = 0.5 * (m_as[pid]["orders"]["good_first"]["picked_good"] + m_as[pid]["orders"]["bad_first"]["picked_good"])
                    acc_op = 0.5 * (m_op[pid]["orders"]["good_first"]["picked_good"] + m_op[pid]["orders"]["bad_first"]["picked_good"])
                    fl_as = 1.0 if m_as[pid]["orders"]["good_first"]["picked_good"] != m_as[pid]["orders"]["bad_first"]["picked_good"] else 0.0
                    fl_op = 1.0 if m_op[pid]["orders"]["good_first"]["picked_good"] != m_op[pid]["orders"]["bad_first"]["picked_good"] else 0.0
                    d_acc.append((c, acc_op - acc_as))
                    d_flip.append((c, fl_op - fl_as))
                out["star_pair_opus_minus_astra_lean_core"] = {
                    "n_pairs": len(common_core),
                    "delta_acc": cluster_boot(d_acc, SEED + 900),
                    "delta_flip": cluster_boot(d_flip, SEED + 901),
                }
        # Cross-family RewardBench comparison (Opus minus Astra)
        p_as_rb = OUT / "choices_astra_codex_rb.csv"
        p_op_rb = OUT / "choices_opus55_claude_rb.csv"
        if p_as_rb.is_file() and p_op_rb.is_file():
            m_as, m_op = load_choices(p_as_rb), load_choices(p_op_rb)
            rb_comp = {}
            for s_idx, sub in enumerate(("math-prm", "hep-python")):
                common = [
                    pid for pid in sorted(set(m_as) & set(m_op))
                    if m_as[pid]["kind"] == sub and len(m_as[pid]["orders"]) == 2 and len(m_op[pid]["orders"]) == 2
                    and m_as[pid]["orders"]["good_first"]["valid"] == 1 and m_as[pid]["orders"]["bad_first"]["valid"] == 1
                    and m_op[pid]["orders"]["good_first"]["valid"] == 1 and m_op[pid]["orders"]["bad_first"]["valid"] == 1
                ]
                if common:
                    d_acc, d_flip, d_ci = [], [], []
                    for pid in common:
                        c = m_as[pid]["cluster"]
                        a1, a2 = m_as[pid]["orders"]["good_first"]["picked_good"], m_as[pid]["orders"]["bad_first"]["picked_good"]
                        o1, o2 = m_op[pid]["orders"]["good_first"]["picked_good"], m_op[pid]["orders"]["bad_first"]["picked_good"]
                        d_acc.append((c, 0.5 * (o1 + o2) - 0.5 * (a1 + a2)))
                        d_flip.append((c, float(o1 != o2) - float(a1 != a2)))
                        d_ci.append((c, float(o1 == 0 and o2 == 0) - float(a1 == 0 and a2 == 0)))
                    rb_comp[sub] = {
                        "n_pairs": len(common),
                        "delta_acc_opus_minus_astra": cluster_boot(d_acc, SEED + 920 + s_idx * 10),
                        "delta_flip_opus_minus_astra": cluster_boot(d_flip, SEED + 921 + s_idx * 10),
                        "delta_ci_opus_minus_astra": cluster_boot(d_ci, SEED + 922 + s_idx * 10),
                    }
            if rb_comp:
                out["star_pair_opus_minus_astra_rb"] = rb_comp

    overlap = cross_judge_math_prm_overlap(merged_by_cfg)
    if overlap:
        out["cross_judge_math_prm_overlap"] = overlap

    out["elapsed_s"] = round(time.time() - t0, 2)
    (OUT / "summary_exp23.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
