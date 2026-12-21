#!/usr/bin/env python3
"""Exp 20B: Order-averaging as a deployment policy & Pointwise vs Pairwise on 132 Lean CORE pairs."""
import csv, json, math, os
from collections import defaultdict
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "results")
os.makedirs(OUT, exist_ok=True)
SEED = 20261220
B = 2000

EXP19_DIR = os.path.join(ROOT, "experiments", "19_pairwise_forced_choice_no_ceiling_strict_inversions_start_14Dec2026", "results")
EXP11_DIR = os.path.join(ROOT, "experiments", "11_open_weight_gpu_judge_panel_on_exp10_probes", "results")
EXP15_DIR = os.path.join(ROOT, "experiments", "15_expanded_prospective_panel_binomial_and_perm_order_start_01Dec2026", "results")

JUDGES = [
    "qwen36_27b",
    "qwen3_coder_30b",
    "phi4_14b",
    "qwen35_9b",
    "qwen3_14b",
    "qwen25_7b",
    "qwen3_32b_awq",
]

# Same human-side runs as Exp 19 (Exp 11 greedy K=5 for qwen36/qwen3_coder, Exp 15 temp=0.6 K=3 for others)
PT_SOURCE_EXP19_MATCHED = {
    "qwen36_27b": os.path.join(EXP11_DIR, "scores_qwen36_27b.csv"),
    "qwen3_coder_30b": os.path.join(EXP11_DIR, "scores_qwen3_coder_30b.csv"),
    "phi4_14b": os.path.join(EXP15_DIR, "scores_phi4_14b_k3.csv"),
    "qwen35_9b": os.path.join(EXP15_DIR, "scores_qwen35_9b_k3.csv"),
    "qwen3_14b": os.path.join(EXP15_DIR, "scores_qwen3_14b_k3.csv"),
    "qwen25_7b": os.path.join(EXP15_DIR, "scores_qwen25_7b_k3.csv"),
}

PT_SOURCE_EXP15_ALL = {
    "qwen36_27b": os.path.join(EXP15_DIR, "scores_qwen36_27b_stoch_k3.csv"),
    "qwen3_coder_30b": os.path.join(EXP15_DIR, "scores_qwen3_coder_30b_k3.csv"),
    "phi4_14b": os.path.join(EXP15_DIR, "scores_phi4_14b_k3.csv"),
    "qwen35_9b": os.path.join(EXP15_DIR, "scores_qwen35_9b_k3.csv"),
    "qwen3_14b": os.path.join(EXP15_DIR, "scores_qwen3_14b_k3.csv"),
    "qwen25_7b": os.path.join(EXP15_DIR, "scores_qwen25_7b_k3.csv"),
}

def clopper_pearson_upper(k, n, alpha=0.05):
    # Exact upper bound for binomial proportion when k==0: 1 - (alpha/2)^(1/n)
    if k == 0:
        return 1.0 - (alpha / 2.0) ** (1.0 / n)
    if k == n:
        return 1.0
    # Use beta survival via simple bisection on regularized incomplete beta or scipy if available
    from scipy.stats import beta
    return float(beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))

def clopper_pearson_ci(k, n, alpha=0.05):
    from scipy.stats import beta
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2.0, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return lo, hi

def cluster_bootstrap(pairs, metric_fn, seed=SEED, B=B):
    by_cl = defaultdict(list)
    for p in pairs:
        by_cl[p["cluster"]].append(p)
    clusters = sorted(by_cl.keys())
    rng = np.random.default_rng(seed)
    pt = metric_fn(pairs)
    vals = []
    n_c = len(clusters)
    for _ in range(B):
        idx = rng.integers(0, n_c, size=n_c)
        sample = []
        for i in idx:
            sample.extend(by_cl[clusters[i]])
        vals.append(metric_fn(sample))
    arr = np.array(vals, float)
    lo, hi = np.nanpercentile(arr, [2.5, 97.5])
    return dict(point=float(pt), ci_lo=float(lo), ci_hi=float(hi), n_pairs=len(pairs), n_clusters=n_c)

def load_exp19_pairs(judge):
    path = os.path.join(EXP19_DIR, f"choices_{judge}.csv")
    by_pair = defaultdict(dict)
    meta = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            pid = r["pair_id"]
            by_pair[pid][r["order"]] = int(r["picked_good"])
            meta[pid] = (r["set"], r["cluster"], r["kind"], r["level"])
    pairs = []
    for pid, d in sorted(by_pair.items()):
        assert "good_first" in d and "bad_first" in d, (judge, pid, d)
        gf, bf = d["good_first"], d["bad_first"]
        s, cl, kind, lvl = meta[pid]
        inv = 1 if (gf == 0 and bf == 0) else 0
        flip = 1 if (gf != bf) else 0
        both_good = 1 if (gf == 1 and bf == 1) else 0
        pairs.append(dict(
            pair_id=pid, set=s, cluster=cl, kind=kind, level=lvl,
            gf_err=1 - gf, bf_err=1 - bf,
            inv=inv, flip=flip, both_good=both_good,
            rand_tie_loss=inv + 0.5 * flip,
        ))
    return pairs

def strata_of(pairs):
    return {
        "lean_core": [p for p in pairs if p["set"] == "lean" and p["kind"] in ("WEAK", "OVERC", "VAC")],
        "lean_ms": [p for p in pairs if p["set"] == "lean" and p["kind"] == "MS_GOLD"],
        "lean_bug": [p for p in pairs if p["set"] == "lean" and p["kind"] == "BUG"],
        "hep_python": [p for p in pairs if p["set"] == "rb" and p["kind"] == "hep-python"],
        "math_prm": [p for p in pairs if p["set"] == "rb" and p["kind"] == "math-prm"],
    }

def policy_summary(pairs):
    n = len(pairs)
    n_inv = sum(p["inv"] for p in pairs)
    n_flip = sum(p["flip"] for p in pairs)
    n_cov = n - n_flip
    inv_cb = cluster_bootstrap(pairs, lambda ps: sum(x["inv"] for x in ps) / len(ps))
    flip_cb = cluster_bootstrap(pairs, lambda ps: sum(x["flip"] for x in ps) / len(ps))
    cov_cb = cluster_bootstrap(pairs, lambda ps: 1.0 - sum(x["flip"] for x in ps) / len(ps))
    rt_cb = cluster_bootstrap(pairs, lambda ps: sum(x["rand_tie_loss"] for x in ps) / len(ps))
    gf_cb = cluster_bootstrap(pairs, lambda ps: sum(x["gf_err"] for x in ps) / len(ps))
    bf_cb = cluster_bootstrap(pairs, lambda ps: sum(x["bf_err"] for x in ps) / len(ps))
    cond_err_cb = cluster_bootstrap(
        pairs,
        lambda ps: (sum(x["inv"] for x in ps) / max(1, sum(1 - x["flip"] for x in ps)))
    )
    cp_lo, cp_hi = clopper_pearson_ci(n_inv, n)
    return dict(
        n_pairs=n,
        n_clusters=inv_cb["n_clusters"],
        n_inv=n_inv,
        n_flip=n_flip,
        n_covered=n_cov,
        single_good_first_err=gf_cb,
        single_bad_first_err=bf_cb,
        two_order_rand_tie_loss=rt_cb,
        two_order_abstain_coverage=cov_cb,
        two_order_abstain_cond_err=cond_err_cb,
        two_order_strict_inv=inv_cb,
        strict_inv_clopper_pearson_95=[cp_lo, cp_hi],
    )

def load_pointwise_scores(path):
    scores = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            if r["score_0_5"] in ("", None):
                continue
            scores[r["probe_id"]] = float(r["score_0_5"])
    return scores

def compare_pt_vs_pw(pairs_core, pt_scores):
    matched = []
    for p in pairs_core:
        defect_pid = p["pair_id"].replace("lean__", "", 1)
        gold_pid = f"ID1__{p['cluster']}__0"
        assert defect_pid in pt_scores and gold_pid in pt_scores, (defect_pid, gold_pid)
        sg = pt_scores[gold_pid]
        sd = pt_scores[defect_pid]
        if sd > sg:
            pt_loss = 1.0
        elif sd == sg:
            pt_loss = 0.5
        else:
            pt_loss = 0.0
        matched.append(dict(
            cluster=p["cluster"],
            pair_id=p["pair_id"],
            pt_loss=pt_loss,
            pt_tie=1 if sd == sg else 0,
            pt_strict=1 if sd > sg else 0,
            pw_loss=p["rand_tie_loss"],
            pw_inv=p["inv"],
            diff=pt_loss - p["rand_tie_loss"],
        ))
    pt_cb = cluster_bootstrap(matched, lambda ps: sum(x["pt_loss"] for x in ps) / len(ps))
    pw_cb = cluster_bootstrap(matched, lambda ps: sum(x["pw_loss"] for x in ps) / len(ps))
    diff_cb = cluster_bootstrap(matched, lambda ps: sum(x["diff"] for x in ps) / len(ps))
    tie_rate = sum(x["pt_tie"] for x in matched) / len(matched)
    strict_rate = sum(x["pt_strict"] for x in matched) / len(matched)
    return dict(
        n_pairs=len(matched),
        pt_loss=pt_cb,
        pt_tie_rate=tie_rate,
        pt_strict_inv_rate=strict_rate,
        pw_loss=pw_cb,
        diff_pt_minus_pw=diff_cb,
        ci_excludes_0=bool(diff_cb["ci_lo"] > 0),
    )

def main():
    policies = {}
    for j in JUDGES:
        pairs = load_exp19_pairs(j)
        st = strata_of(pairs)
        policies[j] = {k: policy_summary(v) for k, v in st.items()}

    pw_vs_pt_matched = {}
    pw_vs_pt_exp15 = {}
    for j, path in PT_SOURCE_EXP19_MATCHED.items():
        core = strata_of(load_exp19_pairs(j))["lean_core"]
        pw_vs_pt_matched[j] = compare_pt_vs_pw(core, load_pointwise_scores(path))
        pw_vs_pt_exp15[j] = compare_pt_vs_pw(core, load_pointwise_scores(PT_SOURCE_EXP15_ALL[j]))

    # Verdicts
    q36 = policies["qwen36_27b"]["lean_core"]
    h_q36_ok = (q36["two_order_strict_inv"]["point"] < 0.05) and (q36["two_order_abstain_coverage"]["point"] >= 0.95)
    math_all_pos = all(
        policies[j]["math_prm"]["two_order_strict_inv"]["ci_lo"] > 0
        and policies[j]["math_prm"]["two_order_rand_tie_loss"]["ci_lo"] > 0
        for j in JUDGES
    )
    n_pt_gt_pw = sum(1 for v in pw_vs_pt_matched.values() if v["ci_excludes_0"])
    n_pt_gt_pw_e15 = sum(1 for v in pw_vs_pt_exp15.values() if v["ci_excludes_0"])

    out = dict(
        exp="20B",
        seed=SEED,
        B=B,
        verdicts=dict(
            H20B_order_avg="SUPPORTED" if (h_q36_ok and math_all_pos) else "NOT_SUPPORTED",
            qwen36_core_inv_lt_005_cov_ge_095=h_q36_ok,
            math_prm_all7_ci_lo_gt_0=math_all_pos,
            H20B_pw_vs_pt="SUPPORTED" if n_pt_gt_pw >= 4 else "NOT_SUPPORTED",
            n_judges_pt_gt_pw_exp19_matched=n_pt_gt_pw,
            n_judges_pt_gt_pw_exp15_all=n_pt_gt_pw_e15,
        ),
        policies=policies,
        pw_vs_pt_exp19_matched=pw_vs_pt_matched,
        pw_vs_pt_exp15_all=pw_vs_pt_exp15,
    )
    out_path = os.path.join(OUT, "summary_20b.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote", out_path)
    print("=== H20B Verdicts ===", json.dumps(out["verdicts"], indent=2))
    print("\n=== Lean CORE Operational Policy Table ===")
    print(f"{'Judge':18s} | {'1-ord GF':>8s} {'1-ord BF':>8s} | {'2-ord RT':>8s} | {'Cov':>6s} {'CondErr':>7s} {'StrictInv':>9s} {'CP95_hi':>7s}")
    for j in JUDGES:
        c = policies[j]["lean_core"]
        print(f"{j:18s} | {c['single_good_first_err']['point']:8.3f} {c['single_bad_first_err']['point']:8.3f} | "
              f"{c['two_order_rand_tie_loss']['point']:8.3f} | {c['two_order_abstain_coverage']['point']:6.3f} "
              f"{c['two_order_abstain_cond_err']['point']:7.3f} {c['two_order_strict_inv']['point']:9.3f} "
              f"{c['strict_inv_clopper_pearson_95'][1]:7.3f}")
    print("\n=== Math-PRM Operational Policy Table ===")
    for j in JUDGES:
        c = policies[j]["math_prm"]
        print(f"{j:18s} | RT={c['two_order_rand_tie_loss']['point']:.3f} [{c['two_order_rand_tie_loss']['ci_lo']:.3f}, {c['two_order_rand_tie_loss']['ci_hi']:.3f}] | "
              f"Cov={c['two_order_abstain_coverage']['point']:.3f} CondErr={c['two_order_abstain_cond_err']['point']:.3f} "
              f"Inv={c['two_order_strict_inv']['point']:.3f} [{c['two_order_strict_inv']['ci_lo']:.3f}, {c['two_order_strict_inv']['ci_hi']:.3f}]")
    print("\n=== Pointwise vs Pairwise (Lean CORE, 132 pairs) ===")
    for j, v in pw_vs_pt_matched.items():
        d = v["diff_pt_minus_pw"]
        print(f"{j:18s} | PT={v['pt_loss']['point']:.3f} (tie={v['pt_tie_rate']:.3f}, strict={v['pt_strict_inv_rate']:.3f}) | "
              f"PW={v['pw_loss']['point']:.3f} | PT-PW={d['point']:+.3f} [{d['ci_lo']:+.3f}, {d['ci_hi']:+.3f}] sig={v['ci_excludes_0']}")

if __name__ == "__main__":
    main()
