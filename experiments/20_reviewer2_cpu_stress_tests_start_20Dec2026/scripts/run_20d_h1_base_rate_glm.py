#!/usr/bin/env python3
"""Exp 20D: H1 base-rate & family-clustered dose-response re-analysis over all 56 Exp 03 LLM configurations."""
import csv, json, os
from collections import defaultdict
import numpy as np
from scipy.stats import beta, fisher_exact
import statsmodels.api as sm

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(os.path.dirname(__file__), "..", "results")
os.makedirs(OUT, exist_ok=True)
SEED = 20261220
B = 2000

CSV_PATH = os.path.join(ROOT, "experiments", "03_human_corr_vs_axiomatic_properties_cert_judge", "results", "judge_table.csv")

BASE_FAMILY = {
    "gem31h": "gemini-3.1",
    "luna6h": "luna-6",
    "t2_luna": "luna-6",
    "qwen36": "qwen-3.6",
    "t2_qwen": "qwen-3.6",
    "sol6h": "sol-6",
    "sonnet5m": "sonnet-5",
    "t2_sonnet5": "sonnet-5",
    "opus55x": "opus-5.5",
}

GATE = {"V_ms": 0.10, "V_weak": 0.15, "V_vac": 0.10, "V_overc": 0.25, "V_fmt": 0.10, "V_rep": 0.25}

def cp_ci(k, n, alpha=0.05):
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2.0, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(1.0 - alpha / 2.0, k + 1, n - k))
    return [lo, hi]

def load_rows():
    llms, ctls = [], []
    with open(CSV_PATH) as f:
        for r in csv.DictReader(f):
            if r["kind"] == "control":
                ctls.append(r)
                continue
            row = {
                "config": r["config"],
                "harness": r["harness"],
                "family_raw": r["family"],
                "base_family": BASE_FAMILY[r["family"]],
                "prompt": r["prompt"],
                "rho": float(r["rho_heldout"]),
            }
            for k in ("V_bug", "V_ms", "V_weak", "V_vac", "V_overc", "V_fmt", "V_rep"):
                row[k] = float(r[k])
            for k, thr in GATE.items():
                row["fail_" + k] = int(row[k] > thr)
            row["fail_gate_all"] = int(any(row["fail_" + k] for k in GATE))
            row["fail_weak_or_rep"] = int(row["fail_V_weak"] or row["fail_V_rep"])
            row["high_rho"] = int(row["rho"] >= 0.70)
            row["is_t2"] = int(row["harness"] == "terminus2")
            llms.append(row)
    return llms, ctls

def fit_clustered_glm(rows, y_key, family_type="binomial", add_harness=False):
    y = np.array([r[y_key] for r in rows], float)
    if add_harness:
        X = sm.add_constant(np.column_stack([[r["rho"] for r in rows], [r["is_t2"] for r in rows]]))
    else:
        X = sm.add_constant(np.array([r["rho"] for r in rows], float))
    groups = np.array([r["base_family"] for r in rows])
    fam = sm.families.Binomial() if family_type == "binomial" else sm.families.Gaussian()
    model = sm.GLM(y, X, family=fam)
    res = model.fit(cov_type="cluster", cov_kwds={"groups": groups})
    slope = float(res.params[1])
    se = float(res.bse[1])
    ci = res.conf_int()
    pval = float(res.pvalues[1])

    # Family-cluster bootstrap (G=6 clusters)
    by_fam = defaultdict(list)
    for r in rows:
        by_fam[r["base_family"]].append(r)
    fams = sorted(by_fam.keys())
    rng = np.random.default_rng(SEED)
    boot_slopes = []
    for _ in range(B):
        chosen = rng.choice(fams, size=len(fams), replace=True)
        samp = []
        for f in chosen:
            samp.extend(by_fam[f])
        yb = np.array([r[y_key] for r in samp], float)
        if family_type == "binomial" and (yb.min() == yb.max()):
            continue
        if add_harness:
            Xb = sm.add_constant(np.column_stack([[r["rho"] for r in samp], [r["is_t2"] for r in samp]]))
        else:
            Xb = sm.add_constant(np.array([r["rho"] for r in samp], float))
        try:
            rb = sm.GLM(yb, Xb, family=fam).fit(maxiter=100)
            if np.isfinite(rb.params[1]) and abs(rb.params[1]) < 100:
                boot_slopes.append(float(rb.params[1]))
        except Exception:
            pass
    b_lo, b_hi = np.percentile(boot_slopes, [2.5, 97.5])
    return dict(
        slope_rho=slope,
        cluster_se=se,
        cluster_ci_95=[float(ci[1][0]), float(ci[1][1])],
        cluster_p=pval,
        family_boot_ci_95=[float(b_lo), float(b_hi)],
        n_boot_valid=len(boot_slopes),
    )

def rate_block(rows):
    n = len(rows)
    out = {"n": n}
    for key in ("fail_gate_all", "fail_V_weak", "fail_V_rep", "fail_V_ms", "fail_V_vac", "fail_V_overc", "fail_V_fmt"):
        k = sum(r[key] for r in rows)
        out[key] = dict(k=k, n=n, rate=k / n, cp95=cp_ci(k, n))
    out["mean_V_weak"] = float(np.mean([r["V_weak"] for r in rows]))
    out["mean_V_rep"] = float(np.mean([r["V_rep"] for r in rows]))
    out["mean_rho"] = float(np.mean([r["rho"] for r in rows]))
    return out

def main():
    llms, ctls = load_rows()
    high = [r for r in llms if r["rho"] >= 0.70]
    low = [r for r in llms if r["rho"] < 0.70]
    # Top decile (top 6 of 56)
    sorted_rho = sorted(llms, key=lambda r: r["rho"], reverse=True)
    top_dec = sorted_rho[:6]
    rest_dec = sorted_rho[6:]

    by_family = {}
    for fam in sorted({r["base_family"] for r in llms}):
        sub = [r for r in llms if r["base_family"] == fam]
        by_family[fam] = rate_block(sub)

    # Fisher exact (descriptive, treating configs as i.i.d.)
    fe_weak = fisher_exact([[sum(r["fail_V_weak"] for r in high), len(high) - sum(r["fail_V_weak"] for r in high)],
                            [sum(r["fail_V_weak"] for r in low), len(low) - sum(r["fail_V_weak"] for r in low)]])
    fe_rep = fisher_exact([[sum(r["fail_V_rep"] for r in high), len(high) - sum(r["fail_V_rep"] for r in high)],
                           [sum(r["fail_V_rep"] for r in low), len(low) - sum(r["fail_V_rep"] for r in low)]])

    models = dict(
        logit_fail_V_weak=fit_clustered_glm(llms, "fail_V_weak", "binomial", False),
        logit_fail_V_weak_adj_harness=fit_clustered_glm(llms, "fail_V_weak", "binomial", True),
        logit_fail_V_rep=fit_clustered_glm(llms, "fail_V_rep", "binomial", False),
        logit_fail_V_rep_adj_harness=fit_clustered_glm(llms, "fail_V_rep", "binomial", True),
        ols_V_weak=fit_clustered_glm(llms, "V_weak", "gaussian", False),
        ols_V_rep=fit_clustered_glm(llms, "V_rep", "gaussian", False),
    )

    weak_neg_sig = models["logit_fail_V_weak"]["cluster_ci_95"][1] < 0 and models["logit_fail_V_weak"]["family_boot_ci_95"][1] < 0
    rep_includes_0 = models["logit_fail_V_rep"]["cluster_ci_95"][0] <= 0 <= models["logit_fail_V_rep"]["cluster_ci_95"][1]

    out = dict(
        exp="20D",
        seed=SEED,
        B=B,
        n_llm=len(llms),
        n_families=len(by_family),
        verdicts=dict(
            H20D_dose_response="SUPPORTED" if (weak_neg_sig and rep_includes_0) else "PARTIAL",
            weak_slope_neg_sig_both_cluster_and_boot=weak_neg_sig,
            rep_slope_includes_0=rep_includes_0,
        ),
        overall=rate_block(llms),
        strata=dict(
            high_rho_ge_070=rate_block(high),
            low_rho_lt_070=rate_block(low),
            top_decile_n6=rate_block(top_dec),
            rest_n50=rate_block(rest_dec),
        ),
        fisher_exact_descriptive=dict(
            V_weak_high_vs_low=dict(odds_ratio=float(fe_weak[0]), p=float(fe_weak[1])),
            V_rep_high_vs_low=dict(odds_ratio=float(fe_rep[0]), p=float(fe_rep[1])),
        ),
        by_family=by_family,
        models=models,
    )
    out_path = os.path.join(OUT, "summary_20d.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote", out_path)
    print("=== H20D Verdicts ===", json.dumps(out["verdicts"], indent=2))
    print("\n=== Strata Failure Rates ===")
    for name, blk in [("ALL 56", out["overall"]), ("rho>=0.70 (22)", out["strata"]["high_rho_ge_070"]),
                      ("rho<0.70 (34)", out["strata"]["low_rho_lt_070"]), ("Top decile (6)", out["strata"]["top_decile_n6"])]:
        print(f"{name:16s} | GateAll={blk['fail_gate_all']['k']}/{blk['n']} | "
              f"V_weak={blk['fail_V_weak']['k']}/{blk['n']} ({blk['fail_V_weak']['rate']:.3f}) | "
              f"V_rep={blk['fail_V_rep']['k']}/{blk['n']} ({blk['fail_V_rep']['rate']:.3f}) | mean_Vw={blk['mean_V_weak']:.3f}")
    print("\n=== By Base Family (6 families) ===")
    for fam, blk in by_family.items():
        print(f"{fam:12s} (n={blk['n']:2d}, mean_rho={blk['mean_rho']:.3f}) | "
              f"GateAll={blk['fail_gate_all']['k']}/{blk['n']} | V_weak={blk['fail_V_weak']['k']}/{blk['n']} | V_rep={blk['fail_V_rep']['k']}/{blk['n']}")
    print("\n=== Family-Clustered GLMs ===")
    for k, m in models.items():
        print(f"{k:30s} | slope={m['slope_rho']:+.3f} (SE={m['cluster_se']:.3f}) | "
              f"clust95=[{m['cluster_ci_95'][0]:+.3f}, {m['cluster_ci_95'][1]:+.3f}] p={m['cluster_p']:.4g} | "
              f"boot95=[{m['family_boot_ci_95'][0]:+.3f}, {m['family_boot_ci_95'][1]:+.3f}]")

if __name__ == "__main__":
    main()
