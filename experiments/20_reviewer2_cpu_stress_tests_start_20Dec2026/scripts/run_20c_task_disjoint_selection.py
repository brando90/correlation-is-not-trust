#!/usr/bin/env python3
"""Exp 20C: Strictly held-out task-split selection rules (eliminates PROP_x same-task circularity).
Reads private items.jsonl IN PLACE on skampere1 (never written out). Reuses Exp 18 exact loader.
"""
import json, os, sys, time
from multiprocessing import Pool
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EXP))
OUT = os.path.join(EXP, "results")
os.makedirs(OUT, exist_ok=True)

SEED = 20261220
R_SPLITS = int(os.environ.get("EXP20C_R", "200"))
NPROC = int(os.environ.get("EXP20_NPROC", "16"))
TOL = 1e-12
LAMBDAS = [0.0, 0.25, 0.5, 0.75, 1.0]

sys.path.insert(0, os.path.join(ROOT, "experiments", "18_selection_uncertainty_of_human_metric_judge_picks_start_13Dec2026", "scripts"))
import selection_uncertainty as su

G = {}
def init_worker(st):
    G.update(st)

def pick_min(vals):
    v = np.asarray(vals, float)
    v = np.where(np.isnan(v), np.inf, v)
    return np.flatnonzero(np.abs(v - v.min()) <= TOL)

def pick_max(vals):
    v = np.asarray(vals, float)
    v = np.where(np.isnan(v), -np.inf, v)
    return np.flatnonzero(np.abs(v - v.max()) <= TOL)

def minmax(vals):
    v = np.asarray(vals, float)
    lo, hi = np.nanmin(v), np.nanmax(v)
    if not np.isfinite(hi - lo) or (hi - lo) <= TOL:
        return np.zeros_like(v)
    return (v - lo) / (hi - lo)

def prop_rate_on_mask(V, mask, keys):
    # Mean violation rate across keys on tasks where mask==1 (strictly audit_train tasks)
    rates = []
    for k in keys:
        num = (V[k][:, :, 0] * mask).sum(1)
        den = (V[k][:, :, 1] * mask).sum(1)
        rates.append(np.where(den > 0, num / np.maximum(den, 1e-12), np.nan))
    return np.nanmean(np.vstack(rates), axis=0)

def human_stats_for_split(h, tr_set, ho_set):
    # Re-split all 25 human tasks (both train and val/test items from items.jsonl) into tr_set (10) and ho_set (15)
    ix = [i for i, t in enumerate(h["all_task"]) if t in tr_set]
    jx = [i for i, t in enumerate(h["all_task"]) if t in ho_set]
    tr_s = h["all_s"][ix]; tr_R = [h["all_R"][i] for i in ix]
    ho_s = h["all_s"][jx]; ho_R = [h["all_R"][i] for i in jx]
    fit = su.e07.fit_ce_ordinal(tr_s, tr_R)
    L = su.e07.per_item_losses(fit(ho_s), ho_R)
    sp = su.e07.spearman_corr(list(ho_s * 5.0), [float(np.mean(r)) for r in ho_R])
    return dict(rps=float(L["rps"].mean()), ce=float(L["ce"].mean()), tvd=float(L["tvd"].mean()),
                spearman=np.nan if sp is None else float(sp))

def run_one_split(args):
    r, mode = args  # mode: "full_cv" or "canon_human"
    rng = np.random.default_rng(SEED + (0 if mode == "full_cv" else 50000) + r)
    all_h_tasks = G["all_h_tasks"]
    if mode == "full_cv":
        perm_h = rng.permutation(len(all_h_tasks))
        tr_set = set(all_h_tasks[i] for i in perm_h[:10])
        ho_set = set(all_h_tasks[i] for i in perm_h[10:])
        S = {n: human_stats_for_split(G["human_all"][n], tr_set, ho_set) for n in G["names"]}
    else:
        S = G["canon_S"]

    out = {}
    for pname in ("POOLED_H1", "POOLED_ALL17"):
        P = G["dec"][pname]
        pn = P["names"]
        T = len(P["tasks"])
        perm_t = rng.permutation(T)
        half = T // 2
        tr_mask = np.zeros(T, float); te_mask = np.zeros(T, float)
        tr_mask[perm_t[:half]] = 1.0; te_mask[perm_t[half:]] = 1.0

        rps_v = np.array([S[n]["rps"] for n in pn], float)
        ce_v = np.array([S[n]["ce"] for n in pn], float)
        sp_v = np.array([S[n]["spearman"] for n in pn], float)
        idx_rps = pick_min(rps_v)
        idx_ce = pick_min(ce_v)
        idx_corr = pick_max(sp_v)
        idx_def = np.array([pn.index("e10_astra_codex")])

        out[pname] = {}
        for dkey, prop_keys in (("D1_weak_xfer", su.e17.PROP_RULES["PROP_no_weak"]),
                                ("D1_overc_xfer", su.e17.PROP_RULES["PROP_no_overc"]),
                                ("D1", su.e17.PROP_RULES["PROP"])):
            X = P["L"][dkey]  # J x T
            ok_te = (~np.isnan(X).any(0)) & (te_mask > 0)
            ok_tr = (~np.isnan(X).any(0)) & (tr_mask > 0)
            if not ok_te.any() or not ok_tr.any():
                continue
            te_loss = X[:, ok_te].mean(1)
            # Strictly task-disjoint property audit computed ONLY on tr_mask tasks
            v_lko = prop_rate_on_mask(P["V"], tr_mask, prop_keys)
            v_full = prop_rate_on_mask(P["V"], tr_mask, su.e17.PROP_RULES["PROP"])
            idx_prop_lko = pick_min(v_lko)
            idx_prop_full = pick_min(v_full)

            # Combined Human + Property (fixed lambda=0.5)
            rps_norm = minmax(rps_v)
            vlko_norm = minmax(v_lko)
            idx_hp_fixed = pick_min(0.5 * rps_norm + 0.5 * vlko_norm)

            # Nested 5-fold CV inside tr_mask tasks to select lambda in LAMBDAS
            tr_idx = np.flatnonzero(ok_tr)
            folds = np.array_split(tr_idx, min(5, len(tr_idx)))
            best_lam = 0.5; best_cv = np.inf
            for lam in LAMBDAS:
                fold_losses = []
                for f_i in range(len(folds)):
                    val_f = folds[f_i]
                    in_tr = np.zeros(T, float)
                    for f_j in range(len(folds)):
                        if f_j != f_i:
                            in_tr[folds[f_j]] = 1.0
                    if in_tr.sum() == 0:
                        continue
                    v_in = prop_rate_on_mask(P["V"], in_tr, prop_keys)
                    picks_in = pick_min((1.0 - lam) * rps_norm + lam * minmax(v_in))
                    fold_losses.append(float(X[picks_in][:, val_f].mean()))
                cv_score = float(np.mean(fold_losses))
                if cv_score < best_cv - TOL:
                    best_cv = cv_score; best_lam = lam
            idx_hp_nested = pick_min((1.0 - best_lam) * rps_norm + best_lam * vlko_norm)

            rules = {
                "RPS": idx_rps,
                "CE": idx_ce,
                "CORR": idx_corr,
                "PROP_disjoint_lko": idx_prop_lko,
                "PROP_disjoint_full": idx_prop_full,
                "HUMAN_PLUS_PROP_fixed": idx_hp_fixed,
                "HUMAN_PLUS_PROP_nested": idx_hp_nested,
                "FIXED_DEFAULT": idx_def,
            }
            rec = {k: float(te_loss[v].mean()) for k, v in rules.items()}
            rec["RANDOM"] = float(te_loss.mean())
            rec["ORACLE_test"] = float(te_loss.min())
            rec["best_lam"] = float(best_lam)
            rec["n_train_tasks"] = int(ok_tr.sum())
            rec["n_test_tasks"] = int(ok_te.sum())
            rec["picks"] = {k: [pn[i] for i in v] for k, v in rules.items()}
            out[pname][dkey] = rec
    return out

def agg_diff(splits, pname, dkey, r_a, r_b):
    vals = [s[pname][dkey][r_a] - s[pname][dkey][r_b] for s in splits if dkey in s[pname]]
    a = np.array(vals, float)
    return dict(
        mean=float(a.mean()),
        sd=float(a.std(ddof=1)),
        ci95=[float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))],
        p_gt_0=float((a > 0).mean()),
        p_ge_005=float((a >= 0.05).mean()),
        n_splits=int(len(a)),
    )

def main():
    t0 = time.time()
    items, cfgs17, names, human, tr_tasks, ho_tasks, panels, dec = su.setup()
    # Build unified 25-task human dict per config for full_cv
    all_h_tasks = sorted(set(tr_tasks) | set(ho_tasks))
    human_all = {}
    for n in names:
        h = human[n]
        human_all[n] = dict(
            all_s=np.concatenate([h["tr_s"], h["ho_s"]]),
            all_R=h["tr_R"] + h["ho_R"],
            all_task=h["tr_task"] + h["ho_task"],
        )
    full_mtr = {t: 1 for t in tr_tasks}; full_mho = {t: 1 for t in ho_tasks}
    canon_S = {n: su.stats_for(human[n], full_mtr, full_mho) for n in names}
    st = dict(names=names, all_h_tasks=all_h_tasks, human_all=human_all, canon_S=canon_S, dec=dec)
    init_worker(st)

    summary = dict(exp="20C", seed=SEED, R_splits=R_SPLITS, modes={})
    with Pool(NPROC, initializer=init_worker, initargs=(st,)) as pool:
        for mode in ("full_cv", "canon_human"):
            splits = pool.map(run_one_split, [(r, mode) for r in range(R_SPLITS)])
            m_out = {}
            for pname in ("POOLED_H1", "POOLED_ALL17"):
                m_out[pname] = {}
                for dkey in ("D1_weak_xfer", "D1_overc_xfer", "D1"):
                    rule_means = {}
                    for rk in ("RPS", "CE", "CORR", "PROP_disjoint_lko", "PROP_disjoint_full",
                               "HUMAN_PLUS_PROP_fixed", "HUMAN_PLUS_PROP_nested", "FIXED_DEFAULT", "RANDOM", "ORACLE_test"):
                        arr = np.array([s[pname][dkey][rk] for s in splits], float)
                        rule_means[rk] = dict(mean=float(arr.mean()), sd=float(arr.std(ddof=1)),
                                              ci95=[float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))])
                    contrasts = {
                        "RPS_minus_PROP_lko": agg_diff(splits, pname, dkey, "RPS", "PROP_disjoint_lko"),
                        "RPS_minus_PROP_full": agg_diff(splits, pname, dkey, "RPS", "PROP_disjoint_full"),
                        "RPS_minus_HP_fixed": agg_diff(splits, pname, dkey, "RPS", "HUMAN_PLUS_PROP_fixed"),
                        "RPS_minus_HP_nested": agg_diff(splits, pname, dkey, "RPS", "HUMAN_PLUS_PROP_nested"),
                        "CORR_minus_RPS": agg_diff(splits, pname, dkey, "CORR", "RPS"),
                        "CORR_minus_PROP_lko": agg_diff(splits, pname, dkey, "CORR", "PROP_disjoint_lko"),
                        "CORR_minus_HP_fixed": agg_diff(splits, pname, dkey, "CORR", "HUMAN_PLUS_PROP_fixed"),
                    }
                    # Top selection frequencies
                    freqs = {}
                    for rk in ("RPS", "CORR", "PROP_disjoint_lko", "HUMAN_PLUS_PROP_fixed", "HUMAN_PLUS_PROP_nested"):
                        cnt = {}
                        for s in splits:
                            for p in s[pname][dkey]["picks"][rk]:
                                cnt[p] = cnt.get(p, 0) + 1.0 / len(s[pname][dkey]["picks"][rk])
                        freqs[rk] = {k: round(v / len(splits), 3) for k, v in sorted(cnt.items(), key=lambda x: -x[1])[:5]}
                    m_out[pname][dkey] = dict(
                        n_train_tasks=splits[0][pname][dkey]["n_train_tasks"],
                        n_test_tasks=splits[0][pname][dkey]["n_test_tasks"],
                        mean_nested_lambda=float(np.mean([s[pname][dkey]["best_lam"] for s in splits])),
                        rule_losses=rule_means,
                        contrasts=contrasts,
                        top_pick_freqs=freqs,
                    )
            summary["modes"][mode] = m_out

    summary["elapsed_s"] = round(time.time() - t0, 1)
    out_path = os.path.join(OUT, "summary_20c.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print("Wrote", out_path, "in", summary["elapsed_s"], "s")
    for mode in ("full_cv", "canon_human"):
        print(f"\n=== MODE: {mode} ===")
        for pname in ("POOLED_H1", "POOLED_ALL17"):
            for dkey in ("D1_weak_xfer", "D1_overc_xfer"):
                b = summary["modes"][mode][pname][dkey]
                rl = b["rule_losses"]; ct = b["contrasts"]
                print(f"{pname:13s} {dkey:14s} (tr={b['n_train_tasks']}, te={b['n_test_tasks']}) | "
                      f"RPS={rl['RPS']['mean']:.3f} CORR={rl['CORR']['mean']:.3f} PROP_lko={rl['PROP_disjoint_lko']['mean']:.3f} "
                      f"HP_fix={rl['HUMAN_PLUS_PROP_fixed']['mean']:.3f} HP_nest={rl['HUMAN_PLUS_PROP_nested']['mean']:.3f} "
                      f"RAND={rl['RANDOM']['mean']:.3f} | RPS-PROP_lko={ct['RPS_minus_PROP_lko']['mean']:+.3f} {ct['RPS_minus_PROP_lko']['ci95']} "
                      f"RPS-HP_fix={ct['RPS_minus_HP_fixed']['mean']:+.3f} {ct['RPS_minus_HP_fixed']['ci95']}")

if __name__ == "__main__":
    main()
