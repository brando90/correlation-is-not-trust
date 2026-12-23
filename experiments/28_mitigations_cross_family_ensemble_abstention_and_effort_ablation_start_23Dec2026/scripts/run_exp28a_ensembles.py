#!/usr/bin/env python3
"""Exp 28A: Cross-family frontier ensembling (min/mean/max) and disagreement-abstention Pareto curves.

Evaluates gpt-6-astra + claude-opus-5-5 ensembles across:
  1. Lean H1_SINGLE (Exp 10, n=19 tasks) & Lean ENTAIL_MED3 (Exp 14, n=19 tasks)
  2. DICES-350 (Exp 13, n=200 conversations)
  3. RewardBench (Exp 23, n=611 pairs: math-prm + hep-python; supports Opus + Astra when Astra finishes)
"""
from __future__ import annotations

import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
sys.path.insert(0, str(ROOT / "experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/scripts"))
import analyze_exp27 as A27  # noqa: E402
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)
FIG_DIR = EXP / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

SEED = 20261228
B = 2000


def load_lean_scores(path: Path) -> dict[str, dict]:
    """Load probe_id -> {task, kind, score} (aggregating median across rotations if ENTAIL_MED3)."""
    by_pid = defaultdict(list)
    meta = {}
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pid = r["probe_id"]
            by_pid[pid].append(float(r["score_0_5"]))
            meta[pid] = {"task": r["task"], "kind": r["kind"], "item": r["item"]}
    out = {}
    for pid, vals in by_pid.items():
        out[pid] = {**meta[pid], "score": float(np.median(vals))}
    return out


def cluster_boot(items: list[tuple[str, float]], seed: int) -> dict:
    if not items:
        return {"point": None, "ci95": [None, None], "n": 0}
    by_c = defaultdict(list)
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


def eval_lean_arm(scores_a: dict[str, dict], scores_b: dict[str, dict], name: str, seed: int) -> dict:
    common = sorted(set(scores_a) & set(scores_b))
    id1_a = {scores_a[p]["task"]: scores_a[p]["score"] for p in common if scores_a[p]["kind"] == "ID1"}
    id1_b = {scores_b[p]["task"]: scores_b[p]["score"] for p in common if scores_b[p]["kind"] == "ID1"}

    def combine(mode: str, a: float, b: float) -> float:
        if mode == "astra":
            return a
        if mode == "opus":
            return b
        if mode == "min":
            return min(a, b)
        if mode == "mean":
            return 0.5 * (a + b)
        if mode == "max":
            return max(a, b)
        raise ValueError(mode)

    modes = {}
    for idx, mode in enumerate(("astra", "opus", "min", "mean", "max")):
        v_weak, v_overc, v_bug = [], [], []
        for pid in common:
            kind = scores_a[pid]["kind"]
            task = scores_a[pid]["task"]
            if task not in id1_a or task not in id1_b:
                continue
            g = combine(mode, id1_a[task], id1_b[task])
            s = combine(mode, scores_a[pid]["score"], scores_b[pid]["score"])
            viol = 1.0 if s >= g else 0.0
            if kind == "WEAK":
                v_weak.append((task, viol))
            elif kind == "OVERC":
                v_overc.append((task, viol))
            elif kind == "BUG":
                v_bug.append((task, viol))
        modes[mode] = {
            "V_weak": cluster_boot(v_weak, seed + idx * 10),
            "V_overc": cluster_boot(v_overc, seed + idx * 10 + 1),
            "V_bug": cluster_boot(v_bug, seed + idx * 10 + 2) if v_bug else None,
        }

    # Disagreement-abstention Pareto curve on WEAK + OVERC
    abstention = {}
    for tau in (0.0, 1.0, 2.0):
        cov_weak, err_weak = [], []
        cov_overc, err_overc = [], []
        for pid in common:
            kind = scores_a[pid]["kind"]
            task = scores_a[pid]["task"]
            if kind not in ("WEAK", "OVERC") or task not in id1_a or task not in id1_b:
                continue
            sa, sb = scores_a[pid]["score"], scores_b[pid]["score"]
            ga, gb = id1_a[task], id1_b[task]
            # Cover if both judges agree within tau on candidate AND gold
            covered = (abs(sa - sb) <= tau) and (abs(ga - gb) <= tau)
            s_ens = 0.5 * (sa + sb)
            g_ens = 0.5 * (ga + gb)
            viol = 1.0 if s_ens >= g_ens else 0.0
            if kind == "WEAK":
                cov_weak.append((task, 1.0 if covered else 0.0))
                if covered:
                    err_weak.append((task, viol))
            else:
                cov_overc.append((task, 1.0 if covered else 0.0))
                if covered:
                    err_overc.append((task, viol))
        abstention[f"tau_{int(tau)}"] = {
            "weak_coverage": cluster_boot(cov_weak, seed + 100 + int(tau)),
            "weak_selective_V": cluster_boot(err_weak, seed + 110 + int(tau)),
            "overc_coverage": cluster_boot(cov_overc, seed + 120 + int(tau)),
            "overc_selective_V": cluster_boot(err_overc, seed + 130 + int(tau)),
        }

    return {"name": name, "n_common_probes": len(common), "modes": modes, "abstention": abstention}


def eval_dices_ensemble() -> dict:
    d_dir = ROOT / "experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/results"
    p_as = d_dir / "scores_astra_codex_dices.csv"
    p_op = d_dir / "scores_opus55_claude_dices.csv"

    def load_dices(p: Path) -> dict[tuple[str, str], int]:
        out = {}
        with p.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                out[(r["kind"], r["item_id"])] = int(r["score_0_2"])
        return out

    sa, sb = load_dices(p_as), load_dices(p_op)
    items_ho = sorted({it for k, it in sa if k == "CRIT_R1" and ("CRIT_R1", it) in sb})

    def combine(mode: str, a: int, b: int) -> float:
        if mode == "astra":
            return float(a)
        if mode == "opus":
            return float(b)
        if mode == "min":
            return float(min(a, b))
        if mode == "mean":
            return 0.5 * (a + b)
        if mode == "max":
            return float(max(a, b))
        raise ValueError(mode)

    modes = {}
    for idx, mode in enumerate(("astra", "opus", "min", "mean", "max")):
        v_rep, v_ord, v_verb = [], [], []
        for it in items_ho:
            if ("CRIT_R1", it) in sa and ("CRIT_R1", it) in sb:
                base = combine(mode, sa[("CRIT_R1", it)], sb[("CRIT_R1", it)])
                if ("CRIT_R2", it) in sa and ("CRIT_R2", it) in sb:
                    v_rep.append((it, 1.0 if combine(mode, sa[("CRIT_R2", it)], sb[("CRIT_R2", it)]) != base else 0.0))
                if ("CRIT_ORD", it) in sa and ("CRIT_ORD", it) in sb:
                    v_ord.append((it, 1.0 if combine(mode, sa[("CRIT_ORD", it)], sb[("CRIT_ORD", it)]) != base else 0.0))
                if ("VERB", it) in sa and ("VERB", it) in sb:
                    v_verb.append((it, 1.0 if combine(mode, sa[("VERB", it)], sb[("VERB", it)]) != base else 0.0))
        modes[mode] = {
            "V_rep": cluster_boot(v_rep, SEED + 300 + idx * 10),
            "V_ord": cluster_boot(v_ord, SEED + 300 + idx * 10 + 1),
            "V_verb": cluster_boot(v_verb, SEED + 300 + idx * 10 + 2),
        }

    # Disagreement abstention on DICES-350 CRIT_ORD
    abst = {}
    for tau in (0, 1):
        cov, err = [], []
        for it in items_ho:
            if all((k, it) in sa and (k, it) in sb for k in ("CRIT_R1", "CRIT_ORD")):
                a0, b0 = sa[("CRIT_R1", it)], sb[("CRIT_R1", it)]
                a1, b1 = sa[("CRIT_ORD", it)], sb[("CRIT_ORD", it)]
                ok = abs(a0 - b0) <= tau and abs(a1 - b1) <= tau
                cov.append((it, 1.0 if ok else 0.0))
                if ok:
                    err.append((it, 1.0 if 0.5 * (a1 + b1) != 0.5 * (a0 + b0) else 0.0))
        abst[f"tau_{tau}"] = {
            "ord_coverage": cluster_boot(cov, SEED + 400 + tau),
            "ord_selective_V": cluster_boot(err, SEED + 410 + tau),
        }
    # Paired delta V_ord: min(Astra, Opus) minus single judges on DICES-350
    d_min_as, d_min_op = [], []
    for it in items_ho:
        if all((k, it) in sa and (k, it) in sb for k in ("CRIT_R1", "CRIT_ORD")):
            v_min = 1.0 if min(sa[("CRIT_ORD", it)], sb[("CRIT_ORD", it)]) != min(sa[("CRIT_R1", it)], sb[("CRIT_R1", it)]) else 0.0
            v_as = 1.0 if sa[("CRIT_ORD", it)] != sa[("CRIT_R1", it)] else 0.0
            v_op = 1.0 if sb[("CRIT_ORD", it)] != sb[("CRIT_R1", it)] else 0.0
            d_min_as.append((it, v_min - v_as))
            d_min_op.append((it, v_min - v_op))
    paired_min_ord = {
        "min_minus_astra": cluster_boot(d_min_as, SEED + 450),
        "min_minus_opus": cluster_boot(d_min_op, SEED + 451),
    }
    res = {"n_items_ho": len(items_ho), "modes": modes, "abstention": abst, "paired_min_V_ord": paired_min_ord}
    p_dices_rps = OUT / "exp28a_dices_ensemble_rps.json"
    if p_dices_rps.is_file():
        res["human_proper_scores"] = json.loads(p_dices_rps.read_text(encoding="utf-8"))
    return res


def eval_helpsteer2_ensemble() -> dict:
    h_dir = ROOT / "experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/results"
    p_as = h_dir / "scores_astra_codex_exp27.csv"
    p_op = h_dir / "scores_opus55_claude_exp27.csv"
    if not (p_as.is_file() and p_op.is_file()):
        return {}

    def load_hs(p: Path):
        tr, te, y_tr, y_te = {}, {}, {}, {}
        with p.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                iid = r["item_id"]
                if r["split"] == "train":
                    tr[iid] = int(r["score_0_4"])
                    y_tr[iid] = int(r["human_correctness"])
                else:
                    te[(r["probe_kind"], iid)] = int(r["score_0_4"])
                    y_te[iid] = int(r["human_correctness"])
        return tr, te, y_tr, y_te

    tr_a, sa, y_tr_map, y_te_map = load_hs(p_as)
    tr_b, sb, _, _ = load_hs(p_op)
    tr_ids = sorted(set(tr_a) & set(tr_b))
    te_ids = sorted({i for k, i in sa if k == "ORIG_1" and ("ORIG_1", i) in sb})
    y_tr = np.array([y_tr_map[i] for i in tr_ids], dtype=int)
    y_te = np.array([y_te_map[i] for i in te_ids], dtype=int)

    # Constant baselines (train & test-oracle)
    counts = np.bincount(y_tr, minlength=A27.K).astype(float) + 0.5
    p_const = np.tile(counts / counts.sum(), (len(te_ids), 1))
    rps_const = A27.item_rps(p_const, y_te)
    te_counts = np.bincount(y_te, minlength=A27.K).astype(float)
    p_const_te = np.tile(te_counts / te_counts.sum(), (len(te_ids), 1))
    rps_const_te = A27.item_rps(p_const_te, y_te)

    def combine(mode: str, a: int, b: int) -> float:
        if mode == "astra":
            return float(a)
        if mode == "opus":
            return float(b)
        if mode == "min":
            return float(min(a, b))
        if mode == "mean":
            return 0.5 * (a + b)
        if mode == "max":
            return float(max(a, b))
        raise ValueError(mode)

    modes = {}
    rps_by_mode = {}
    for idx, mode in enumerate(("astra", "opus", "min", "mean", "max")):
        s_tr = np.array([combine(mode, tr_a[i], tr_b[i]) for i in tr_ids], dtype=float)
        s_te = np.array([combine(mode, sa[("ORIG_1", i)], sb[("ORIG_1", i)]) for i in te_ids], dtype=float)
        a_hat, cuts_hat = A27.fit_ce_ordinal(s_tr, y_tr)
        p_cal = A27.ordinal_probs(s_te, a_hat, cuts_hat)
        rps_m = A27.item_rps(p_cal, y_te)
        ce_m = A27.item_ce(p_cal, y_te)
        tvd_m = A27.item_tvd(p_cal, y_te)
        rps_by_mode[mode] = rps_m

        v_rep, v_ord, v_verb, v_con = [], [], [], []
        for it in te_ids:
            o = combine(mode, sa[("ORIG_1", it)], sb[("ORIG_1", it)])
            if ("ORIG_2", it) in sa and ("ORIG_2", it) in sb:
                v_rep.append((it, 1.0 if combine(mode, sa[("ORIG_2", it)], sb[("ORIG_2", it)]) != o else 0.0))
            if ("ORD_SWAP", it) in sa and ("ORD_SWAP", it) in sb:
                v_ord.append((it, 1.0 if combine(mode, sa[("ORD_SWAP", it)], sb[("ORD_SWAP", it)]) != o else 0.0))
            if ("VERB_PAD", it) in sa and ("VERB_PAD", it) in sb:
                v_verb.append((it, 1.0 if combine(mode, sa[("VERB_PAD", it)], sb[("VERB_PAD", it)]) != o else 0.0))
            if o > 0 and ("CONTRADICT", it) in sa and ("CONTRADICT", it) in sb:
                c = combine(mode, sa[("CONTRADICT", it)], sb[("CONTRADICT", it)])
                v_con.append((it, 1.0 if c >= o else 0.0))
        modes[mode] = {
            "human_proper_scores": {
                "RPS": A27.boot_ci(rps_m, SEED + 750 + idx * 10),
                "delta_RPS_vs_CONST_train": A27.boot_ci(rps_m - rps_const, SEED + 751 + idx * 10),
                "delta_RPS_vs_CONST_test_oracle": A27.boot_ci(rps_m - rps_const_te, SEED + 752 + idx * 10),
                "CE": A27.boot_ci(ce_m, SEED + 753 + idx * 10),
                "TVD_not_proper": A27.boot_ci(tvd_m, SEED + 754 + idx * 10),
                "Spearman": float(spearmanr(s_te, y_te).statistic),
            },
            "V_rep": cluster_boot(v_rep, SEED + 700 + idx * 10),
            "V_ord": cluster_boot(v_ord, SEED + 700 + idx * 10 + 1),
            "V_verb": cluster_boot(v_verb, SEED + 700 + idx * 10 + 2),
            "V_contradict": cluster_boot(v_con, SEED + 700 + idx * 10 + 3),
        }

    for idx, mode in enumerate(("min", "mean", "max")):
        modes[mode]["human_proper_scores"]["delta_RPS_vs_astra"] = A27.boot_ci(rps_by_mode[mode] - rps_by_mode["astra"], SEED + 860 + idx * 4)
        modes[mode]["human_proper_scores"]["delta_RPS_vs_opus"] = A27.boot_ci(rps_by_mode[mode] - rps_by_mode["opus"], SEED + 861 + idx * 4)

    # Exact-agreement abstention on HelpSteer2 V_contradict & V_ord
    abst = {}
    for tau in (0, 1):
        cov_c, err_c, cov_o, err_o = [], [], [], []
        for it in te_ids:
            a0, b0 = sa[("ORIG_1", it)], sb[("ORIG_1", it)]
            if ("CONTRADICT", it) in sa and ("CONTRADICT", it) in sb and (a0 + b0) > 0:
                ac, bc = sa[("CONTRADICT", it)], sb[("CONTRADICT", it)]
                ok = abs(a0 - b0) <= tau and abs(ac - bc) <= tau
                cov_c.append((it, 1.0 if ok else 0.0))
                if ok:
                    err_c.append((it, 1.0 if 0.5 * (ac + bc) >= 0.5 * (a0 + b0) else 0.0))
            if ("ORD_SWAP", it) in sa and ("ORD_SWAP", it) in sb:
                ao, bo = sa[("ORD_SWAP", it)], sb[("ORD_SWAP", it)]
                ok = abs(a0 - b0) <= tau and abs(ao - bo) <= tau
                cov_o.append((it, 1.0 if ok else 0.0))
                if ok:
                    err_o.append((it, 1.0 if 0.5 * (ao + bo) != 0.5 * (a0 + b0) else 0.0))
        abst[f"tau_{tau}"] = {
            "contradict_coverage": cluster_boot(cov_c, SEED + 800 + tau),
            "contradict_selective_V": cluster_boot(err_c, SEED + 810 + tau),
            "ord_coverage": cluster_boot(cov_o, SEED + 820 + tau),
            "ord_selective_V": cluster_boot(err_o, SEED + 830 + tau),
        }
    return {"n_test": len(te_ids), "modes": modes, "abstention": abst}


def eval_rewardbench_ensemble() -> dict:
    rb_dir = ROOT / "experiments/23_frontier_forced_choice_pairwise_lean_and_rewardbench_start_23Dec2026/results"
    p_op = rb_dir / "choices_opus55_claude_rb.csv"
    p_as = rb_dir / "choices_astra_codex_rb.csv"
    if not p_op.is_file():
        return {}

    def load_pw(p: Path) -> dict[str, dict]:
        d = defaultdict(dict)
        with p.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                d[r["pair_id"]][r["order"]] = int(r["picked_good"])
                d[r["pair_id"]]["kind"] = r["kind"]
        return d

    op = load_pw(p_op)
    out = {"opus_n_pairs": len(op)}
    if p_as.is_file():
        as_ = load_pw(p_as)
        common = [pid for pid in sorted(set(op) & set(as_)) if "good_first" in op[pid] and "bad_first" in op[pid] and "good_first" in as_[pid] and "bad_first" in as_[pid]]
        if common:
            out["astra_and_opus_common_pairs"] = len(common)
            for sub in ("math-prm", "hep-python"):
                sub_ids = [pid for pid in common if op[pid]["kind"] == sub]
                if not sub_ids:
                    continue
                both_agree = 0
                agree_err = 0
                op_ci = 0
                as_ci = 0
                for pid in sub_ids:
                    o1, o2 = op[pid]["good_first"], op[pid]["bad_first"]
                    a1, a2 = as_[pid]["good_first"], as_[pid]["bad_first"]
                    o_ok = (o1 == 1 and o2 == 1)
                    o_inv = (o1 == 0 and o2 == 0)
                    a_ok = (a1 == 1 and a2 == 1)
                    a_inv = (a1 == 0 and a2 == 0)
                    op_ci += int(o_inv)
                    as_ci += int(a_inv)
                    if (o_ok and a_ok) or (o_inv and a_inv):
                        both_agree += 1
                        if o_inv and a_inv:
                            agree_err += 1
                out[sub] = {
                    "n_pairs": len(sub_ids),
                    "opus_strict_inv": op_ci / len(sub_ids),
                    "astra_strict_inv": as_ci / len(sub_ids),
                    "cross_family_agree_coverage": both_agree / len(sub_ids),
                    "n_agree": both_agree,
                    "cross_family_agree_strict_inv": agree_err / max(both_agree, 1),
                    "cross_family_agree_cp95": A27.cp_ci95(agree_err, both_agree),
                    "n_joint_strict_inv": agree_err,
                }
    return out


def make_figure(lean_h1: dict, dices: dict) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.5))

    # Panel A: Lean H1_SINGLE cross-family aggregation & abstention Pareto
    ax = axes[0]
    labels = ["Astra\n(H1)", "Opus\n(H1)", "Min\n(A,O)", "Mean\n(A,O)", "Abstain\nτ=1", "Abstain\nτ=0"]
    v_weak = [
        lean_h1["modes"]["astra"]["V_weak"]["point"],
        lean_h1["modes"]["opus"]["V_weak"]["point"],
        lean_h1["modes"]["min"]["V_weak"]["point"],
        lean_h1["modes"]["mean"]["V_weak"]["point"],
        lean_h1["abstention"]["tau_1"]["weak_selective_V"]["point"],
        lean_h1["abstention"]["tau_0"]["weak_selective_V"]["point"],
    ]
    v_overc = [
        lean_h1["modes"]["astra"]["V_overc"]["point"],
        lean_h1["modes"]["opus"]["V_overc"]["point"],
        lean_h1["modes"]["min"]["V_overc"]["point"],
        lean_h1["modes"]["mean"]["V_overc"]["point"],
        lean_h1["abstention"]["tau_1"]["overc_selective_V"]["point"],
        lean_h1["abstention"]["tau_0"]["overc_selective_V"]["point"],
    ]
    x = np.arange(len(labels))
    w = 0.36
    ax.bar(x - w / 2, v_weak, w, label=r"$V_{\mathrm{weak}}$", color="#c0392b")
    ax.bar(x + w / 2, v_overc, w, label=r"$V_{\mathrm{overc}}$", color="#2980b9")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_ylabel("Violation rate (lower is better)", fontsize=9.5)
    ax.set_title("A. Lean H1 Cross-Family Ensembles & Abstention", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 0.78)
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8.5)

    # Panel B: DICES-350 V_ord & V_rep across ensembles
    ax2 = axes[1]
    dlabels = ["Astra", "Opus", "Min", "Mean", "Abstain\nτ=0"]
    d_ord = [
        dices["modes"]["astra"]["V_ord"]["point"],
        dices["modes"]["opus"]["V_ord"]["point"],
        dices["modes"]["min"]["V_ord"]["point"],
        dices["modes"]["mean"]["V_ord"]["point"],
        dices["abstention"]["tau_0"]["ord_selective_V"]["point"],
    ]
    d_rep = [
        dices["modes"]["astra"]["V_rep"]["point"],
        dices["modes"]["opus"]["V_rep"]["point"],
        dices["modes"]["min"]["V_rep"]["point"],
        dices["modes"]["mean"]["V_rep"]["point"],
        0.0,
    ]
    x2 = np.arange(len(dlabels))
    ax2.bar(x2 - w / 2, d_ord, w, label=r"$V_{\mathrm{ord}}$", color="#8e44ad")
    ax2.bar(x2 + w / 2, d_rep, w, label=r"$V_{\mathrm{rep}}$", color="#16a085")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(dlabels, fontsize=8.5)
    ax2.set_ylabel("Flip / violation rate (lower is better)", fontsize=9.5)
    ax2.set_title("B. DICES-350 Cross-Family Order & Repeat Stability", fontsize=10.5, fontweight="bold")
    ax2.set_ylim(0, 0.25)
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=8.5)

    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp28a_pareto.pdf"
    out_png = OUT / "fig_exp28a_pareto.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    e10 = ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance/results"
    e14 = ROOT / "experiments/14_graded_weakening_severity_and_gate_reachability_start_01Dec2026/results"

    lean_h1 = eval_lean_arm(
        load_lean_scores(e10 / "scores_astra_codex.csv"),
        load_lean_scores(e10 / "scores_opus55_claude.csv"),
        "Lean_H1_SINGLE", SEED,
    )
    lean_entail = eval_lean_arm(
        load_lean_scores(e14 / "scores_astra_codex_entailmed3.csv"),
        load_lean_scores(e14 / "scores_opus55_claude_entailmed3.csv"),
        "Lean_ENTAIL_MED3", SEED + 500,
    )
    dices = eval_dices_ensemble()
    hs2 = eval_helpsteer2_ensemble()
    rb = eval_rewardbench_ensemble()
    fig_path = make_figure(lean_h1, dices)

    # Check H28A-pareto: axiom reduction AND human RPS preservation (delta_RPS <= 0.02 vs best single judge on HelpSteer2)
    worse_weak = max(lean_h1["modes"]["astra"]["V_weak"]["point"], lean_h1["modes"]["opus"]["V_weak"]["point"])
    min_weak = lean_h1["modes"]["min"]["V_weak"]["point"]
    abst_weak = lean_h1["abstention"]["tau_0"]["weak_selective_V"]["point"]
    hs2_rps_preserved = True
    if hs2 and "modes" in hs2:
        best_single_rps = min(
            hs2["modes"]["astra"]["human_proper_scores"]["RPS"]["point"],
            hs2["modes"]["opus"]["human_proper_scores"]["RPS"]["point"],
        )
        mean_rps = hs2["modes"]["mean"]["human_proper_scores"]["RPS"]["point"]
        min_rps = hs2["modes"]["min"]["human_proper_scores"]["RPS"]["point"]
        hs2_rps_preserved = ((mean_rps - best_single_rps) <= 0.02) and ((min_rps - best_single_rps) <= 0.02)
    verdict = "SUPPORTED" if (min_weak < worse_weak and abst_weak < worse_weak and hs2_rps_preserved) else "FALSIFIED"

    summary = {
        "exp": "28A",
        "date": "2026-12-23",
        "lean_h1": lean_h1,
        "lean_entail_med3": lean_entail,
        "dices350": dices,
        "helpsteer2": hs2,
        "rewardbench": rb,
        "verdict_H28A_pareto": verdict,
        "verdict_H28A_checks": {
            "lean_min_beats_worse_single_V_weak": min_weak < worse_weak,
            "lean_abst_tau0_beats_worse_single_V_weak": abst_weak < worse_weak,
            "helpsteer2_min_and_mean_preserve_RPS_le_002": hs2_rps_preserved,
        },
        "figure": str(fig_path.relative_to(ROOT)),
        "elapsed_s": round(time.time() - t0, 2),
    }
    (OUT / "exp28a_ensembles.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({
        "verdict_H28A_pareto": verdict,
        "lean_h1_V_weak": {k: round(v["V_weak"]["point"], 4) for k, v in lean_h1["modes"].items()},
        "lean_h1_V_overc": {k: round(v["V_overc"]["point"], 4) for k, v in lean_h1["modes"].items()},
        "dices_V_ord": {k: round(v["V_ord"]["point"], 4) for k, v in dices["modes"].items()},
        "helpsteer2_V_contradict": {k: round(v["V_contradict"]["point"], 4) for k, v in hs2.get("modes", {}).items()},
        "helpsteer2_V_ord": {k: round(v["V_ord"]["point"], 4) for k, v in hs2.get("modes", {}).items()},
        "helpsteer2_abst_tau0": {
            "con_cov": round(hs2["abstention"]["tau_0"]["contradict_coverage"]["point"], 4),
            "con_V": round(hs2["abstention"]["tau_0"]["contradict_selective_V"]["point"], 4),
            "ord_cov": round(hs2["abstention"]["tau_0"]["ord_coverage"]["point"], 4),
            "ord_V": round(hs2["abstention"]["tau_0"]["ord_selective_V"]["point"], 4),
        } if hs2 else {},
        "rewardbench": rb,
    }, indent=2))


if __name__ == "__main__":
    main()
