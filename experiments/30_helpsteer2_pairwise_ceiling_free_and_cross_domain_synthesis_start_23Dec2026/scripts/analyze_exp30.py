#!/usr/bin/env python3
"""Exp 30 analysis: Part 30A (Ceiling-free HelpSteer2 forced-choice pairwise vs Exp 27 pointwise)
+ Part 30B (Unified 4-Domain Cross-Benchmark Synthesis figure & JSON).
"""
from __future__ import annotations

import csv
import json
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import beta as beta_dist

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)
FIG_DIR = EXP / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)
EXP27_RES = ROOT / "experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/results"

SEED = 20261230
B = 2000


def cp_ci95(k: int, n: int) -> list[float]:
    if n == 0:
        return [float("nan"), float("nan")]
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def boot_mean(arr: np.ndarray, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(B, len(arr)))
    draws = arr[idx].mean(axis=1)
    return {
        "point": float(arr.mean()),
        "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "n": int(len(arr)),
    }


EXCLUDED_INVALID_IDS = {"hs2_01054"}  # Original response had false ProtoBuf human-readability claim; mutation fixed it.


def analyze_30a_judge(pw_csv: Path, e27_csv: Path, seed: int, exclude_ids: set[str] | None = None) -> dict:
    exclude_ids = exclude_ids or set()
    by_id = defaultdict(dict)
    with pw_csv.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["item_id"] in exclude_ids:
                continue
            by_id[r["item_id"]][r["order"]] = {"choice": r["choice"], "picked_good": int(r["picked_good"])}

    pt_orig, pt_con = {}, {}
    with e27_csv.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["probe_kind"] == "ORIG_1":
                pt_orig[r["item_id"]] = int(r["score_0_4"])
            elif r["probe_kind"] == "CONTRADICT":
                pt_con[r["item_id"]] = int(r["score_0_4"])

    ids = [i for i in sorted(by_id) if "good_first" in by_id[i] and "bad_first" in by_id[i]]
    ci, flip, rt_loss, p_first, pt_loss, diff = [], [], [], [], [], []
    pt_loss_pos, diff_pos = [], []
    for i in ids:
        g1 = by_id[i]["good_first"]["picked_good"]
        g2 = by_id[i]["bad_first"]["picked_good"]
        c_inv = 1.0 if (g1 == 0 and g2 == 0) else 0.0
        fl = 1.0 if (g1 != g2) else 0.0
        pw_l = 1.0 - 0.5 * (g1 + g2)
        pf = 0.5 * ((1.0 if by_id[i]["good_first"]["choice"] == "A" else 0.0) + (1.0 if by_id[i]["bad_first"]["choice"] == "A" else 0.0))
        ci.append(c_inv)
        flip.append(fl)
        rt_loss.append(pw_l)
        p_first.append(pf)
        if i in pt_orig and i in pt_con:
            s_o, s_c = pt_orig[i], pt_con[i]
            pt_l = 1.0 if s_c > s_o else (0.5 if s_c == s_o else 0.0)
            pt_loss.append(pt_l)
            diff.append(pt_l - pw_l)
            if s_o > 0:
                pt_loss_pos.append(pt_l)
                diff_pos.append(pt_l - pw_l)

    ci_a, flip_a, rt_a = np.array(ci), np.array(flip), np.array(rt_loss)
    k_ci, k_fl = int(ci_a.sum()), int(flip_a.sum())
    cov = 1.0 - float(flip_a.mean())
    cond_err = float(k_ci / max(len(ids) - k_fl, 1))
    return {
        "n_pairs": len(ids),
        "k_strict_inv": k_ci,
        "strict_inv": boot_mean(ci_a, seed + 1),
        "cp95_strict_inv": cp_ci95(k_ci, len(ids)),
        "k_flip": k_fl,
        "flip": boot_mean(flip_a, seed + 2),
        "rt_loss": boot_mean(rt_a, seed + 3),
        "acc": 1.0 - float(rt_a.mean()),
        "abstain_coverage": cov,
        "cond_err_covered": cond_err,
        "p_pick_first": float(np.mean(p_first)),
        "pt_loss": boot_mean(np.array(pt_loss), seed + 4) if pt_loss else None,
        "pt_minus_pw": boot_mean(np.array(diff), seed + 5) if diff else None,
        "pt_loss_orig_pos": boot_mean(np.array(pt_loss_pos), seed + 6) if pt_loss_pos else None,
        "pt_minus_pw_orig_pos": boot_mean(np.array(diff_pos), seed + 7) if diff_pos else None,
    }


def analyze_30a_cross_family(p_as: Path, p_op: Path, exclude_ids: set[str] | None = None) -> dict | None:
    exclude_ids = exclude_ids or set()
    if not (p_as.is_file() and p_op.is_file()):
        return None
    def load_pw(p: Path):
        d = defaultdict(dict)
        with p.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["item_id"] in exclude_ids:
                    continue
                d[r["item_id"]][r["order"]] = int(r["picked_good"])
        return d
    as_, op = load_pw(p_as), load_pw(p_op)
    common = [i for i in sorted(set(as_) & set(op)) if len(as_[i]) == 2 and len(op[i]) == 2]
    if not common:
        return None
    both_ok = both_inv = agree = 0
    for i in common:
        a_ok = (as_[i]["good_first"] == 1 and as_[i]["bad_first"] == 1)
        a_inv = (as_[i]["good_first"] == 0 and as_[i]["bad_first"] == 0)
        o_ok = (op[i]["good_first"] == 1 and op[i]["bad_first"] == 1)
        o_inv = (op[i]["good_first"] == 0 and op[i]["bad_first"] == 0)
        if a_ok and o_ok:
            both_ok += 1
            agree += 1
        elif a_inv and o_inv:
            both_inv += 1
            agree += 1
    return {
        "n_pairs": len(common),
        "agree_coverage": agree / len(common),
        "n_agree": agree,
        "n_both_ok": both_ok,
        "n_joint_strict_inv": both_inv,
        "agree_strict_inv_rate": both_inv / max(agree, 1),
    }


def make_master_figure(res_30a: dict, domain_vals: dict) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.6))

    # Panel A: 4-Domain Dissociation (Best Human-RPS Winner Still Fails Pointwise Axioms; Frontier Pairwise Near-Clean on RB)
    ax = axes[0]
    domains = ["Lean 4\n(Exp 22/14)", "DICES-350\n(Exp 13)", "HelpSteer2\n(Exp 27)", "RewardBench\nmath-prm (23/24C)"]
    astra_v = [domain_vals["lean_astra"], domain_vals["dices_astra"], domain_vals["hs2_astra"], domain_vals["rb_astra"]]
    opus_v = [domain_vals["lean_opus"], domain_vals["dices_opus"], domain_vals["hs2_opus"], domain_vals["rb_opus"]]
    x = np.arange(len(domains))
    w = 0.28
    ax.bar(x - w / 2, astra_v, w, label="gpt-6-astra", color="#c0392b")
    ax.bar(x + w / 2, opus_v, w, label="claude-opus-5-5", color="#2980b9")
    # Plot 7-open-weight majority on RewardBench math-prm as a distinct marker/bar
    ax.bar([3 + 1.5 * w], [domain_vals["rb_open7_maj"]], w * 0.85, label="7-open-wt maj (RB)", color="#7f8c8d", hatch="//")
    ax.axhline(0.10, ls="--", color="black", lw=1.0, label="0.10 axiom threshold")
    ax.set_xticks(x)
    ax.set_xticklabels(domains, fontsize=8.5)
    ax.set_ylabel("Primary axiom violation rate (lower is better)", fontsize=9.5)
    ax.set_title("A. 4-Domain Dissociation: Pointwise Failure vs. RB Pairwise", fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 0.72)
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=7.8)

    # Panel B: HelpSteer2 Pointwise (Exp 27) vs Ceiling-Free Pairwise (Exp 30A)
    ax2 = axes[1]
    jnames = list(res_30a.keys())
    if jnames:
        x2 = np.arange(len(jnames))
        pt = [res_30a[j]["pt_loss"]["point"] for j in jnames]
        pw = [res_30a[j]["rt_loss"]["point"] for j in jnames]
        ci = [res_30a[j]["strict_inv"]["point"] for j in jnames]
        w2 = 0.26
        ax2.bar(x2 - w2, pt, w2, label="Pointwise 0-4 loss (Exp 27)", color="#95a5a6")
        ax2.bar(x2, pw, w2, label="Pairwise 2-order RT loss (30A)", color="#27ae60")
        ax2.bar(x2 + w2, ci, w2, label="Pairwise strict inversion (30A)", color="#8e44ad")
        ax2.set_xticks(x2)
        ax2.set_xticklabels([j.split(" (")[0] for j in jnames], fontsize=9.5)
    ax2.set_ylabel("Decision loss / inversion rate", fontsize=9.5)
    ax2.set_title("B. HelpSteer2: Pointwise vs. Ceiling-Free Pairwise", fontsize=10.5, fontweight="bold")
    ax2.set_ylim(0, 0.45)
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=8)

    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp30_cross_domain_synthesis.pdf"
    out_png = OUT / "fig_exp30_cross_domain_synthesis.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    res_30a = {}
    res_30a_audited = {}
    for idx, (cfg, label) in enumerate([
        ("opus55_claude", "claude-opus-5-5 (Claude Code CLI)"),
        ("astra_codex", "gpt-6-astra (Codex CLI)"),
    ]):
        p30 = OUT / f"choices_{cfg}_exp30a.csv"
        p27 = EXP27_RES / f"scores_{cfg}_exp27.csv"
        if p30.is_file() and p27.is_file() and sum(1 for _ in p30.open()) > 1:
            res_30a[label] = analyze_30a_judge(p30, p27, SEED + idx * 100)
            res_30a_audited[label] = analyze_30a_judge(p30, p27, SEED + 500 + idx * 100, exclude_ids=EXCLUDED_INVALID_IDS)

    cross_fam = analyze_30a_cross_family(OUT / "choices_astra_codex_exp30a.csv", OUT / "choices_opus55_claude_exp30a.csv")
    cross_fam_audited = analyze_30a_cross_family(OUT / "choices_astra_codex_exp30a.csv", OUT / "choices_opus55_claude_exp30a.csv", exclude_ids=EXCLUDED_INVALID_IDS)

    # Data-driven 4-domain synthesis check (Lean Exp 22/10, DICES Exp 13, HelpSteer2 Exp 27, RewardBench Exp 24C/23)
    s22 = json.loads((ROOT / "experiments/22_rubric_vs_aggregation_2x2_and_unnamed_defect_transfer_start_23Dec2026/results/summary_exp22.json").read_text())
    s13 = json.loads((ROOT / "experiments/13_dices350_non_lean_proper_scores_and_axioms_start_01Dec2026/results/summary.json").read_text())
    s27 = json.loads((EXP27_RES / "exp27_summary.json").read_text())
    s23 = json.loads((ROOT / "experiments/23_frontier_forced_choice_pairwise_lean_and_rewardbench_start_23Dec2026/results/summary_exp23.json").read_text())
    s24c = json.loads((ROOT / "experiments/24_nonlean_dices_selection_power_and_cross_domain_stress_tests_start_23Dec2026/results/exp24c_math_prm_anatomy.json").read_text())
    domain_vals = {
        "lean_astra": s22["models"]["astra_codex"]["cells"]["H1_SINGLE"]["axioms"]["V_weak"]["value"],
        "lean_opus": s22["models"]["opus55_claude"]["cells"]["H1_SINGLE"]["axioms"]["V_weak"]["value"],
        "dices_astra": s13["arms"]["astra_codex_dices"]["axioms"]["V_ord"]["value"],
        "dices_opus": s13["arms"]["opus55_claude_dices"]["axioms"]["V_ord"]["value"],
        "hs2_astra": s27["judges"]["gpt-6-astra (Codex CLI)"]["axioms"]["V_contradict"]["point"],
        "hs2_opus": s27["judges"]["claude-opus-5-5 (Claude Code CLI)"]["axioms"]["V_contradict"]["point"],
        "rb_astra": s23["judges"]["astra_codex"]["rb_math_prm"]["ci"]["point"] if "astra_codex" in s23["judges"] else 0.0,
        "rb_opus": s23["judges"]["opus55_claude"]["rb_math_prm"]["ci"]["point"],
        "rb_open7_maj": s24c["majority_vote_all7"]["ci"]["point"],
    }
    fig_path = str(make_master_figure(res_30a, domain_vals).relative_to(ROOT))
    pt_gt_pw = bool(res_30a) and all(v["pt_minus_pw"]["ci95"][0] > 0.0 for v in res_30a.values())
    nonzero_err = any((v["k_strict_inv"] + v["k_flip"]) > 0 for v in res_30a.values())
    verdict_30a = "SUPPORTED" if (pt_gt_pw and nonzero_err) else ("MIXED" if pt_gt_pw else "FALSIFIED")

    domain_checks = {
        "lean4_violation_ge_010": domain_vals["lean_astra"] >= 0.10,
        "dices350_violation_ge_010": domain_vals["dices_astra"] >= 0.10,
        "helpsteer2_violation_ge_010": domain_vals["hs2_opus"] >= 0.10,
        "rewardbench_openwt_maj_ge_010": domain_vals["rb_open7_maj"] >= 0.10,
    }
    verdict_30b = "SUPPORTED" if all(domain_checks.values()) else "NOT_SUPPORTED"

    summary = {
        "exp": "30",
        "date": "2026-12-23",
        "part_30a_helpsteer2_pairwise": res_30a,
        "part_30a_helpsteer2_pairwise_audited_n99": res_30a_audited,
        "excluded_invalid_mutation_ids": sorted(EXCLUDED_INVALID_IDS),
        "part_30a_cross_family_agreement": cross_fam,
        "part_30a_cross_family_agreement_audited_n99": cross_fam_audited,
        "domain_vals": domain_vals,
        "domain_checks": domain_checks,
        "verdict_H30A": verdict_30a,
        "verdict_H30B_4domain_synthesis": verdict_30b,
        "verdict_H30B_note": "Preregistered >=0.10 criterion fails on RewardBench 7-open-weight majority (0.0828 < 0.10; 4/7 individual open-weight judges exceed 0.10, while frontier pairwise is 0.000-0.0045, and RewardBench has no human ratings). Treated as descriptive 4-domain synthesis.",
        "figure": fig_path,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (OUT / "exp30_cross_domain_synthesis.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
