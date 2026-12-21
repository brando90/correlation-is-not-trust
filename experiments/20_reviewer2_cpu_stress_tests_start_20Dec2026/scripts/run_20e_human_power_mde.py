#!/usr/bin/env python3
"""Exp 20E: Human-side power & MDE curve up to n=240 tasks vs compiler-checked Lean probe power.
Reads private items.jsonl IN PLACE on skampere1 (never written out). Reuses Exp 18 exact loader.
"""
import json, math, os, sys, time
from multiprocessing import Pool
import numpy as np
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EXP))
OUT = os.path.join(EXP, "results")
os.makedirs(OUT, exist_ok=True)

SEED = 20261220
B = int(os.environ.get("EXP20_B", "2000"))
NPROC = int(os.environ.get("EXP20_NPROC", "16"))
NS_HUMAN = [15, 30, 60, 120, 240]
NS_LEAN = [5, 8, 10, 15, 20]
Z_POWER80 = 1.959963984540054 + 0.8416212335729143

sys.path.insert(0, os.path.join(ROOT, "experiments", "18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026", "scripts"))
import selection_uncertainty as su

G = {}
def init_worker(st):
    G.update(st)

def eval_scaled_tr(args):
    n_ho, c1, c2, b = args
    rng = np.random.default_rng(SEED + n_ho * 10000 + 5000 + b)
    tr_t = G["tr_tasks"]; ho_t = G["ho_tasks"]
    n_tr = max(10, int(round(n_ho * 10.0 / 15.0)))
    mtr = {t: int(c) for t, c in zip(tr_t, np.bincount(rng.integers(0, len(tr_t), n_tr), minlength=len(tr_t)))}
    mho = {t: int(c) for t, c in zip(ho_t, np.bincount(rng.integers(0, len(ho_t), n_ho), minlength=len(ho_t)))}
    s1 = su.stats_for(G["human"][c1], mtr, mho)
    s2 = su.stats_for(G["human"][c2], mtr, mho)
    return (s2["rps"] - s1["rps"], s2["ce"] - s1["ce"], s2["tvd"] - s1["tvd"], s2["spearman"] - s1["spearman"])

def power_from_se(effect, se):
    if se <= 0 or not np.isfinite(se):
        return float("nan")
    z = abs(effect) / se
    return float(norm.sf(1.959963984540054 - z) + norm.cdf(-1.959963984540054 - z))

def fixed_tr_curve(human, tr_tasks, ho_tasks, c1, c2):
    # Precompute fixed-train ordinal calibration ONCE per config -> exact & <1s!
    h1, h2 = human[c1], human[c2]
    fit1 = su.e07.fit_ce_ordinal(h1["tr_s"], h1["tr_R"])
    fit2 = su.e07.fit_ce_ordinal(h2["tr_s"], h2["tr_R"])
    L1 = su.e07.per_item_losses(fit1(h1["ho_s"]), h1["ho_R"])
    L2 = su.e07.per_item_losses(fit2(h2["ho_s"]), h2["ho_R"])
    # Map ho_task -> item indices
    by_t1 = {t: [i for i, x in enumerate(h1["ho_task"]) if x == t] for t in ho_tasks}
    by_t2 = {t: [i for i, x in enumerate(h2["ho_task"]) if x == t] for t in ho_tasks}
    ho_mean_R1 = np.array([float(np.mean(r)) for r in h1["ho_R"]])
    ho_mean_R2 = np.array([float(np.mean(r)) for r in h2["ho_R"]])
    s1_raw = h1["ho_s"] * 5.0; s2_raw = h2["ho_s"] * 5.0
    out = {}
    for n_ho in NS_HUMAN:
        rng = np.random.default_rng(SEED + n_ho * 10000)
        diffs = np.zeros((B, 4), float)
        for b in range(B):
            chosen = rng.integers(0, len(ho_tasks), n_ho)
            ix1 = [i for t_i in chosen for i in by_t1[ho_tasks[t_i]]]
            ix2 = [i for t_i in chosen for i in by_t2[ho_tasks[t_i]]]
            diffs[b, 0] = L2["rps"][ix2].mean() - L1["rps"][ix1].mean()
            diffs[b, 1] = L2["ce"][ix2].mean() - L1["ce"][ix1].mean()
            diffs[b, 2] = L2["tvd"][ix2].mean() - L1["tvd"][ix1].mean()
            sp1 = su.e07.spearman_corr(list(s1_raw[ix1]), list(ho_mean_R1[ix1]))
            sp2 = su.e07.spearman_corr(list(s2_raw[ix2]), list(ho_mean_R2[ix2]))
            diffs[b, 3] = np.nan if (sp1 is None or sp2 is None) else (sp2 - sp1)
        out[str(n_ho)] = diffs
    return out

def summarize_diffs(diffs, full_eff):
    row = {}
    for idx, m in enumerate(("rps", "ce", "tvd", "spearman")):
        a = diffs[:, idx]; a = a[np.isfinite(a)]
        se = float(a.std(ddof=1))
        row[m] = dict(se=se, mde_80=float(Z_POWER80 * se), power_at_full_eff=power_from_se(full_eff[m], se), mean=float(a.mean()))
    return row

def main():
    t0 = time.time()
    items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec = su.setup()
    st = dict(human=human, tr_tasks=tr_tasks, ho_tasks=ho_tasks)
    init_worker(st)

    full_mtr = {t: 1 for t in tr_tasks}; full_mho = {t: 1 for t in ho_tasks}
    h1_names = panels["POOLED_H1"]
    full_h1 = {n: su.stats_for(human[n], full_mtr, full_mho) for n in h1_names}
    ranked = sorted(h1_names, key=lambda n: full_h1[n]["rps"])
    top1, top2 = ranked[0], ranked[1]
    # Also include Exp 10 canonical pair (e10_opus55_claude vs e10_astra_codex)
    pairs = [
        ("top2_pooled_h1", top1, top2),
        ("exp10_opus_vs_astra", "e10_opus55_claude", "e10_astra_codex"),
    ]

    human_curves = {}
    with Pool(NPROC, initializer=init_worker, initargs=(st,)) as pool:
        for pname, c1, c2 in pairs:
            full_eff = {m: float(full_h1[c2][m] - full_h1[c1][m]) for m in ("rps", "ce", "tvd", "spearman")}
            ft = fixed_tr_curve(human, tr_tasks, ho_tasks, c1, c2)
            human_curves[pname] = dict(c1=c1, c2=c2, full_effect=full_eff,
                                       fixed_tr={k: summarize_diffs(v, full_eff) for k, v in ft.items()},
                                       scaled_tr={})
            for n_ho in NS_HUMAN:
                res = np.array(pool.map(eval_scaled_tr, [(n_ho, c1, c2, b) for b in range(500)]), float)
                human_curves[pname]["scaled_tr"][str(n_ho)] = summarize_diffs(res, full_eff)

    se15_rps = human_curves["top2_pooled_h1"]["fixed_tr"]["15"]["rps"]["se"]
    eff_rps = abs(human_curves["top2_pooled_h1"]["full_effect"]["rps"])
    n_needed_top2_rps = float(15.0 * (Z_POWER80 * se15_rps / max(eff_rps, 1e-9)) ** 2)
    se15_e10 = human_curves["exp10_opus_vs_astra"]["fixed_tr"]["15"]["rps"]["se"]
    eff_e10 = abs(human_curves["exp10_opus_vs_astra"]["full_effect"]["rps"])
    n_needed_e10_rps = float(15.0 * (Z_POWER80 * se15_e10 / max(eff_e10, 1e-9)) ** 2)

    # Compiler-checked Lean probe power for top2_pooled_h1 on D1_weak_xfer
    P = dec["POOLED_H1"]
    i1 = P["names"].index(top1); i2 = P["names"].index(top2)
    X = P["L"]["D1_weak_xfer"]
    ok = ~np.isnan(X[i1]) & ~np.isnan(X[i2])
    diffs_task = X[i2, ok] - X[i1, ok]
    full_lean_eff = float(diffs_task.mean())
    rng = np.random.default_rng(SEED + 777)
    lean_curve = {}
    for n_l in NS_LEAN:
        means = []
        sig_count = 0
        for _ in range(B):
            s = rng.choice(diffs_task, size=n_l, replace=True)
            means.append(float(s.mean()))
            sd_s = float(s.std(ddof=1)) if n_l > 1 else 0.0
            if sd_s > 0 and abs(s.mean()) / (sd_s / math.sqrt(n_l)) > 1.959963984540054:
                sig_count += 1
            elif sd_s == 0 and abs(s.mean()) > 0:
                sig_count += 1
        se_l = float(np.std(means, ddof=1))
        lean_curve[str(n_l)] = dict(se=se_l, mde_80=float(Z_POWER80 * se_l),
                                    power_normal=power_from_se(full_lean_eff, se_l),
                                    power_empirical_t=float(sig_count / B))

    e18_sum = json.load(open(os.path.join(ROOT, "experiments", "18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026", "results", "summary.json")))
    c_wk = e18_sum["panels"]["POOLED_H1"]["decisions"]["D1_weak_xfer"]["CORR_minus_RPS"]
    c_ov = e18_sum["panels"]["POOLED_H1"]["decisions"]["D1_overc_xfer"]["CORR_minus_RPS"]
    se_wk = (c_wk["ci_hi"] - c_wk["ci_lo"]) / (2.0 * 1.959963984540054)
    se_ov = (c_ov["ci_hi"] - c_ov["ci_lo"]) / (2.0 * 1.959963984540054)
    e18_mde = dict(
        D1_weak_xfer=dict(point=c_wk["point"], ci95=[c_wk["ci_lo"], c_wk["ci_hi"]], approx_se=se_wk, mde_80=float(Z_POWER80 * se_wk)),
        D1_overc_xfer=dict(point=c_ov["point"], ci95=[c_ov["ci_lo"], c_ov["ci_hi"]], approx_se=se_ov, mde_80=float(Z_POWER80 * se_ov)),
    )

    h_human_ge_150 = n_needed_top2_rps >= 150.0
    h_lean_le_10 = lean_curve["10"]["power_normal"] >= 0.80
    out = dict(
        exp="20E", seed=SEED, B=B, elapsed_s=round(time.time() - t0, 1),
        verdicts=dict(
            H20E_power="SUPPORTED" if (h_human_ge_150 and h_lean_le_10) else "PARTIAL",
            n_needed_80pct_top2_rps=n_needed_top2_rps,
            n_needed_80pct_exp10_rps=n_needed_e10_rps,
            lean_power_at_n10=lean_curve["10"]["power_normal"],
            lean_full_loss_diff=full_lean_eff,
            lean_n_tasks_total=int(ok.sum()),
        ),
        human_curves=human_curves, lean_curve=lean_curve, exp18_corr_minus_rps_mde_at_n15=e18_mde,
    )
    out_path = os.path.join(OUT, "summary_20e.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print("Wrote", out_path, "in", out["elapsed_s"], "s")
    print("VERDICTS:", json.dumps(out["verdicts"], indent=2))
    print("Exp 18 CORR-RPS MDE at n=15:", json.dumps(e18_mde, indent=2))
    print("Top-2 fixed_tr RPS curve:")
    for n in NS_HUMAN:
        r = human_curves["top2_pooled_h1"]["fixed_tr"][str(n)]["rps"]
        sp = human_curves["top2_pooled_h1"]["fixed_tr"][str(n)]["spearman"]
        print(f"  n={n:3d} | dRPS SE={r['se']:.4f} MDE80={r['mde_80']:.4f} pwr={r['power_at_full_eff']:.3f} | dRho SE={sp['se']:.4f} MDE80={sp['mde_80']:.4f} pwr={sp['power_at_full_eff']:.3f}")
    print("Lean D1_weak_xfer curve:")
    for n in NS_LEAN:
        r = lean_curve[str(n)]
        print(f"  n={n:2d} | SE={r['se']:.4f} MDE80={r['mde_80']:.4f} pwr_norm={r['power_normal']:.3f} pwr_emp={r['power_empirical_t']:.3f}")

if __name__ == "__main__":
    main()
