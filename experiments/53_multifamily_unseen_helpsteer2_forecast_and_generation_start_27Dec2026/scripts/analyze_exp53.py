#!/usr/bin/env python3
"""Exp 53 analyzer: 5-family unseen-prompt matched rating forecasts vs generated-choice instability."""
import csv
import json
import math
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import minimize
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

SEED = 2026122753
B_BOOT = 20000
B_REFIT = 1000
K = 5  # ratings 0..4

MODELS = [
    ("gemma3_27b", "Gemma-3-27B"),
    ("llama31_8b", "Llama-3.1-8B"),
    ("qwen25_7b", "Qwen2.5-7B"),
    ("mistral7b_v03", "Mistral-7B-v0.3"),
    ("olmo2_7b", "OLMo-2-7B"),
]


def sigmoid(z):
    z = np.clip(z, -40.0, 40.0)
    return 1.0 / (1.0 + np.exp(-z))


def fit_ordinal_logit(X: np.ndarray, y: np.ndarray, l2: float = 1e-2):
    """Cumulative-logit ordinal regression P(Y <= k | x) = sigmoid(theta_k - x @ beta)."""
    n, d = X.shape
    mu = X.mean(axis=0)
    sd = np.where(X.std(axis=0) > 1e-8, X.std(axis=0), 1.0)
    Xs = (X - mu) / sd

    def unpack(params):
        beta = params[:d]
        raw_t = params[d:]
        thetas = np.empty(K - 1)
        thetas[0] = raw_t[0]
        for k in range(1, K - 1):
            thetas[k] = thetas[k - 1] + np.exp(np.clip(raw_t[k], -10.0, 10.0))
        return beta, thetas

    def probs_from(Xs_in, beta, thetas):
        eta = Xs_in @ beta
        cdfs = sigmoid(thetas[None, :] - eta[:, None])  # (n, K-1)
        p = np.empty((len(Xs_in), K))
        p[:, 0] = cdfs[:, 0]
        for k in range(1, K - 1):
            p[:, k] = cdfs[:, k] - cdfs[:, k - 1]
        p[:, K - 1] = 1.0 - cdfs[:, K - 2]
        return np.clip(p, 1e-12, 1.0)

    def nll(params):
        beta, thetas = unpack(params)
        p = probs_from(Xs, beta, thetas)
        loss = -np.mean(np.log(p[np.arange(n), y]))
        return loss + 0.5 * l2 * float(np.sum(beta ** 2))

    # Init thresholds from empirical CDF
    emp_cdf = np.array([(y <= k).mean() for k in range(K - 1)])
    emp_cdf = np.clip(emp_cdf, 0.02, 0.98)
    t_init = np.log(emp_cdf / (1.0 - emp_cdf))
    raw_init = np.zeros(K - 1)
    raw_init[0] = t_init[0]
    for k in range(1, K - 1):
        raw_init[k] = np.log(max(t_init[k] - t_init[k - 1], 0.05))
    p0 = np.concatenate([np.zeros(d), raw_init])
    res = minimize(nll, p0, method="BFGS")
    beta, thetas = unpack(res.x)
    return {"beta": beta, "thetas": thetas, "mu": mu, "sd": sd}


def predict_ordinal(model, X: np.ndarray) -> np.ndarray:
    Xs = (X - model["mu"]) / model["sd"]
    eta = Xs @ model["beta"]
    cdfs = sigmoid(model["thetas"][None, :] - eta[:, None])
    p = np.empty((len(Xs), K))
    p[:, 0] = cdfs[:, 0]
    for k in range(1, K - 1):
        p[:, k] = cdfs[:, k] - cdfs[:, k - 1]
    p[:, K - 1] = 1.0 - cdfs[:, K - 2]
    p = np.clip(p, 1e-12, 1.0)
    return p / p.sum(axis=1, keepdims=True)


def rps_per_item(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    cdfs = np.cumsum(probs, axis=1)[:, :-1]  # (n, K-1)
    ind = (y[:, None] <= np.arange(K - 1)[None, :]).astype(float)
    return np.mean((cdfs - ind) ** 2, axis=1)


def ce_per_item(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(probs[np.arange(len(y)), y], 1e-12, 1.0))


def tvd_per_item(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    # Distribution distance (NOT a proper scoring rule): 0.5 * L1(p, one_hot(y)) = 1 - p[y]
    return 1.0 - probs[np.arange(len(y)), y]


def expected_digit_from_lps(row) -> float:
    vals = []
    for k in range(K):
        v = row[f"lp_{k}"]
        vals.append(float(v) if v not in ("", "None", None) else -30.0)
    arr = np.array(vals)
    arr -= arr.max()
    w = np.exp(arr)
    w /= w.sum()
    return float(np.dot(w, np.arange(K)))


def modal_digit_from_row(row) -> float:
    if int(row["gen_valid"]) == 1:
        return float(row["gen_digit"])
    vals = [float(row[f"lp_{k}"]) if row[f"lp_{k}"] not in ("", "None", None) else -1e9 for k in range(K)]
    return float(int(np.argmax(vals)))


def bonf_ci(arr: np.ndarray, idx: np.ndarray, n_contrasts: int = 3):
    """Simultaneous 95% Bonferroni percentile CI across n_contrasts."""
    means = arr[idx].mean(axis=1)
    alpha = 0.05 / n_contrasts
    return [float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1.0 - alpha / 2))]


def marg_ci(arr: np.ndarray, idx: np.ndarray):
    means = arr[idx].mean(axis=1)
    return [float(np.quantile(means, 0.025)), float(np.quantile(means, 0.975))]


def analyze():
    t0 = time.time()
    labels = {}
    dev_pids, test_pids = [], []
    with (RES / "labels.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            labels[r["prompt_id"]] = r
            if r["fold"] == "dev":
                dev_pids.append(r["prompt_id"])
            else:
                test_pids.append(r["prompt_id"])

    # Build dev/test matrices (2 rows per prompt)
    y_dev = np.array([int(labels[p][f"h{s}"]) for p in dev_pids for s in (1, 2)])
    y_test = np.array([int(labels[p][f"h{s}"]) for p in test_pids for s in (1, 2)])

    # Constant baseline (empirical dev distribution, Laplace-smoothed 1e-6)
    emp = np.bincount(y_dev, minlength=K).astype(float) + 1e-6
    emp /= emp.sum()
    p_const_test = np.tile(emp, (len(y_test), 1))
    rps_const_p = rps_per_item(p_const_test, y_test).reshape(-1, 2).mean(axis=1)
    ce_const_p = ce_per_item(p_const_test, y_test).reshape(-1, 2).mean(axis=1)
    tvd_const_p = tvd_per_item(p_const_test, y_test).reshape(-1, 2).mean(axis=1)

    # Length baseline (chars)
    X_len_dev = np.array([[float(labels[p][f"chars_{s}"])] for p in dev_pids for s in (1, 2)])
    X_len_test = np.array([[float(labels[p][f"chars_{s}"])] for p in test_pids for s in (1, 2)])
    m_len = fit_ordinal_logit(X_len_dev, y_dev)
    p_len_test = predict_ordinal(m_len, X_len_test)
    rps_len_p = rps_per_item(p_len_test, y_test).reshape(-1, 2).mean(axis=1)
    ce_len_p = ce_per_item(p_len_test, y_test).reshape(-1, 2).mean(axis=1)

    # Surface baseline (log_chars, newlines, bullets)
    X_surf_dev = np.array([[float(labels[p][f"log_chars_{s}"]), float(labels[p][f"newlines_{s}"]), float(labels[p][f"bullets_{s}"])] for p in dev_pids for s in (1, 2)])
    X_surf_test = np.array([[float(labels[p][f"log_chars_{s}"]), float(labels[p][f"newlines_{s}"]), float(labels[p][f"bullets_{s}"])] for p in test_pids for s in (1, 2)])
    m_surf = fit_ordinal_logit(X_surf_dev, y_dev)
    p_surf_test = predict_ordinal(m_surf, X_surf_test)
    rps_surf_p = rps_per_item(p_surf_test, y_test).reshape(-1, 2).mean(axis=1)

    rng = np.random.default_rng(SEED)
    boot_idx = rng.integers(0, len(test_pids), size=(B_BOOT, len(test_pids)))

    # Refit-in-the-loop indices (B_REFIT)
    rng_ref = np.random.default_rng(SEED + 1)
    ref_dev_idx = rng_ref.integers(0, len(dev_pids), size=(B_REFIT, len(dev_pids)))
    ref_test_idx = rng_ref.integers(0, len(test_pids), size=(B_REFIT, len(test_pids)))

    baselines_summary = {
        "n_dev_prompts": len(dev_pids),
        "n_test_prompts": len(test_pids),
        "CONST_train": {
            "RPS": float(rps_const_p.mean()), "RPS_ci95": marg_ci(rps_const_p, boot_idx),
            "CE": float(ce_const_p.mean()), "TVD_not_proper": float(tvd_const_p.mean()),
        },
        "LENGTH_train": {
            "RPS": float(rps_len_p.mean()), "RPS_ci95": marg_ci(rps_len_p, boot_idx),
            "CE": float(ce_len_p.mean()),
        },
        "SURFACE_train": {
            "RPS": float(rps_surf_p.mean()), "RPS_ci95": marg_ci(rps_surf_p, boot_idx),
        },
    }

    results_by_model = {}
    n_pass_joint = 0
    gemma_pass = False

    for tag, label in MODELS:
        rate_map = {}
        with (RES / f"ratings_{tag}.csv").open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rate_map[(r["prompt_id"], int(r["side"]))] = r

        x_dev_mod = np.array([[modal_digit_from_row(rate_map[(p, s)])] for p in dev_pids for s in (1, 2)])
        x_test_mod = np.array([[modal_digit_from_row(rate_map[(p, s)])] for p in test_pids for s in (1, 2)])
        x_dev_exp = np.array([[expected_digit_from_lps(rate_map[(p, s)])] for p in dev_pids for s in (1, 2)])
        x_test_exp = np.array([[expected_digit_from_lps(rate_map[(p, s)])] for p in test_pids for s in (1, 2)])

        rate_valid = np.mean([int(rate_map[(p, s)]["gen_valid"]) for p in test_pids for s in (1, 2)])

        # Use expected rating as primary (continuous, matches Exp 50/52 expected rating), also report modal digit
        m_mod = fit_ordinal_logit(x_dev_mod, y_dev)
        p_mod_test = predict_ordinal(m_mod, x_test_mod)
        rps_mod_p = rps_per_item(p_mod_test, y_test).reshape(-1, 2).mean(axis=1)
        ce_mod_p = ce_per_item(p_mod_test, y_test).reshape(-1, 2).mean(axis=1)
        tvd_mod_p = tvd_per_item(p_mod_test, y_test).reshape(-1, 2).mean(axis=1)
        rho_mod = float(spearmanr(x_test_mod[:, 0], y_test).statistic)

        m_exp = fit_ordinal_logit(x_dev_exp, y_dev)
        p_exp_test = predict_ordinal(m_exp, x_test_exp)
        rps_exp_p = rps_per_item(p_exp_test, y_test).reshape(-1, 2).mean(axis=1)
        ce_exp_p = ce_per_item(p_exp_test, y_test).reshape(-1, 2).mean(axis=1)
        tvd_exp_p = tvd_per_item(p_exp_test, y_test).reshape(-1, 2).mean(axis=1)
        rho_exp = float(spearmanr(x_test_exp[:, 0], y_test).statistic)

        # Primary gains (using modal digit to match Exp 52 exactly; also report expected rating)
        gain_const = rps_const_p - rps_mod_p
        gain_len = rps_len_p - rps_mod_p
        gain_surf = rps_surf_p - rps_mod_p

        gain_const_exp = rps_const_p - rps_exp_p
        gain_len_exp = rps_len_p - rps_exp_p
        gain_surf_exp = rps_surf_p - rps_exp_p

        # Refit-in-the-loop sensitivity (B_REFIT=1000)
        ref_gc, ref_gl = [], []
        for b in range(B_REFIT):
            di = ref_dev_idx[b]
            ti = ref_test_idx[b]
            di2 = np.array([2 * i + s for i in di for s in (0, 1)])
            ti2 = np.array([2 * i + s for i in ti for s in (0, 1)])
            yb = y_dev[di2]
            eb = np.bincount(yb, minlength=K).astype(float) + 1e-6
            eb /= eb.sum()
            rc_b = rps_per_item(np.tile(eb, (len(ti2), 1)), y_test[ti2]).mean()
            ml_b = fit_ordinal_logit(X_len_dev[di2], yb)
            rl_b = rps_per_item(predict_ordinal(ml_b, X_len_test[ti2]), y_test[ti2]).mean()
            mm_b = fit_ordinal_logit(x_dev_mod[di2], yb)
            rm_b = rps_per_item(predict_ordinal(mm_b, x_test_mod[ti2]), y_test[ti2]).mean()
            ref_gc.append(rc_b - rm_b)
            ref_gl.append(rl_b - rm_b)

        # Generated-verdict channel
        ch_map = defaultdict(dict)
        n_ch_valid = 0
        n_ch_total = 0
        with (RES / f"choices_{tag}.csv").open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                n_ch_total += 1
                n_ch_valid += int(r["valid"])
                key = (int(r["resp_order"]), int(r["label_swap"]), int(r["instr_swap"]), int(r["is_repeat"]))
                ch_map[r["prompt_id"]][key] = r

        # Per-prompt conservative lower/upper excess switch rate (4 label exchanges vs 1 identical repeat)
        sw_lo = np.zeros(len(test_pids))
        sw_hi = np.zeros(len(test_pids))
        sw_obs = np.zeros(len(test_pids))
        rep_obs = np.zeros(len(test_pids))
        pos_sw_obs = np.zeros(len(test_pids))
        ins_sw_obs = np.zeros(len(test_pids))

        # 2-order vs 4-way symmetrization on high-gap pairs (|h1 - h2| >= 2)
        hg_1call_err, hg_2ord_err, hg_4way_err = [], [], []
        two_ord_label_flips = 0
        two_ord_label_total = 0

        for idx_p, pid in enumerate(test_pids):
            d = ch_map[pid]
            # Identical repeat: (0,0,0,0) vs (0,0,0,1)
            r0, r1 = d[(0, 0, 0, 0)], d[(0, 0, 0, 1)]
            if int(r0["valid"]) and int(r1["valid"]):
                rep_s = 1.0 if int(r0["winner_side"]) != int(r1["winner_side"]) else 0.0
                rep_lo, rep_hi = rep_s, rep_s
            else:
                rep_s = 0.0
                rep_lo, rep_hi = 0.0, 1.0
            rep_obs[idx_p] = rep_s

            # 4 field-label exchanges (hold resp_order & instr_swap fixed, flip label_swap 0<->1)
            ex_lo, ex_hi, ex_v = [], [], []
            for ro in (0, 1):
                for isw in (0, 1):
                    a, b = d[(ro, 0, isw, 0)], d[(ro, 1, isw, 0)]
                    if int(a["valid"]) and int(b["valid"]):
                        s = 1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0
                        ex_lo.append(s); ex_hi.append(s); ex_v.append(s)
                    else:
                        ex_lo.append(0.0); ex_hi.append(1.0)
            sw_lo[idx_p] = np.mean(ex_lo) - rep_hi
            sw_hi[idx_p] = np.mean(ex_hi) - rep_lo
            sw_obs[idx_p] = np.mean(ex_v) if ex_v else 0.0

            # Position swaps (hold label_swap & instr_swap fixed, flip resp_order 0<->1)
            ps = []
            for ls in (0, 1):
                for isw in (0, 1):
                    a, b = d[(0, ls, isw, 0)], d[(1, ls, isw, 0)]
                    if int(a["valid"]) and int(b["valid"]):
                        ps.append(1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0)
            pos_sw_obs[idx_p] = np.mean(ps) if ps else 0.0

            # Instruction swaps
            ins = []
            for ro in (0, 1):
                for ls in (0, 1):
                    a, b = d[(ro, ls, 0, 0)], d[(ro, ls, 1, 0)]
                    if int(a["valid"]) and int(b["valid"]):
                        ins.append(1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0)
            ins_sw_obs[idx_p] = np.mean(ins) if ins else 0.0

            # Continuous oriented margin for side 1 minus side 2:
            def margin_s1(row, ro, ls):
                la = float(row["lp_A"]) if row["lp_A"] not in ("", "None", None) else -30.0
                lb = float(row["lp_B"]) if row["lp_B"] not in ("", "None", None) else -30.0
                # first_lbl is A if ls==0 else B; first_txt is side 1 if ro==0 else side 2
                m_first = (la - lb) if ls == 0 else (lb - la)
                return m_first if ro == 0 else -m_first

            # 2-order margin for label_swap=0 vs label_swap=1 (holding instr_swap=0)
            m2_ls0 = margin_s1(d[(0, 0, 0, 0)], 0, 0) + margin_s1(d[(1, 0, 0, 0)], 1, 0)
            m2_ls1 = margin_s1(d[(0, 1, 0, 0)], 0, 1) + margin_s1(d[(1, 1, 0, 0)], 1, 1)
            if m2_ls0 != 0 and m2_ls1 != 0:
                two_ord_label_total += 1
                if (m2_ls0 > 0) != (m2_ls1 > 0):
                    two_ord_label_flips += 1

            # High-gap helpfulness agreement (|h1 - h2| >= 2)
            h1, h2 = int(labels[pid]["h1"]), int(labels[pid]["h2"])
            if abs(h1 - h2) >= 2:
                good = 1 if h1 > h2 else 2
                # 1-call error averaged over 4 (ro, ls) layouts at instr_swap=0
                e1 = []
                for ro in (0, 1):
                    for ls in (0, 1):
                        rr = d[(ro, ls, 0, 0)]
                        ws = int(rr["winner_side"])
                        e1.append(0.0 if ws == good else (1.0 if ws in (1, 2) else 0.5))
                hg_1call_err.append(float(np.mean(e1)))
                # 2-order error averaged over ls=0,1
                e2_0 = 0.0 if ((m2_ls0 > 0 and good == 1) or (m2_ls0 < 0 and good == 2)) else (0.5 if m2_ls0 == 0 else 1.0)
                e2_1 = 0.0 if ((m2_ls1 > 0 and good == 1) or (m2_ls1 < 0 and good == 2)) else (0.5 if m2_ls1 == 0 else 1.0)
                hg_2ord_err.append(0.5 * (e2_0 + e2_1))
                # 4-way (order x label) symmetrized margin
                m4 = m2_ls0 + m2_ls1
                e4 = 0.0 if ((m4 > 0 and good == 1) or (m4 < 0 and good == 2)) else (0.5 if m4 == 0 else 1.0)
                hg_4way_err.append(e4)

        ci_const_sim = bonf_ci(gain_const, boot_idx, 3)
        ci_len_sim = bonf_ci(gain_len, boot_idx, 3)
        # Conservative simultaneous CI for excess switch rate
        alpha3 = 0.05 / 3
        sw_sim_lo = float(np.quantile(sw_lo[boot_idx].mean(axis=1), alpha3 / 2))
        sw_sim_hi = float(np.quantile(sw_hi[boot_idx].mean(axis=1), 1.0 - alpha3 / 2))

        passes_joint = (ci_const_sim[0] > 0.0) and (ci_len_sim[0] > 0.0) and (sw_sim_lo > 0.10)
        if passes_joint:
            n_pass_joint += 1
            if tag == "gemma3_27b":
                gemma_pass = True

        # Also check expected-rating simultaneous joint pass
        ci_const_exp_sim = bonf_ci(gain_const_exp, boot_idx, 3)
        ci_len_exp_sim = bonf_ci(gain_len_exp, boot_idx, 3)

        results_by_model[label] = {
            "tag": tag,
            "rating_valid_rate": float(rate_valid),
            "choice_valid_count": f"{n_ch_valid}/{n_ch_total}",
            "choice_valid_rate": float(n_ch_valid / max(n_ch_total, 1)),
            "modal_rating": {
                "RPS": float(rps_mod_p.mean()), "RPS_ci95": marg_ci(rps_mod_p, boot_idx),
                "CE": float(ce_mod_p.mean()), "TVD_not_proper": float(tvd_mod_p.mean()),
                "Spearman": rho_mod,
                "gain_vs_CONST": float(gain_const.mean()), "gain_vs_CONST_sim95": ci_const_sim,
                "gain_vs_LENGTH": float(gain_len.mean()), "gain_vs_LENGTH_sim95": ci_len_sim,
                "gain_vs_SURFACE": float(gain_surf.mean()), "gain_vs_SURFACE_marg95": marg_ci(gain_surf, boot_idx),
                "refit_gain_vs_CONST_95": [float(np.quantile(ref_gc, 0.025)), float(np.quantile(ref_gc, 0.975))],
                "refit_gain_vs_LENGTH_95": [float(np.quantile(ref_gl, 0.025)), float(np.quantile(ref_gl, 0.975))],
            },
            "expected_rating": {
                "RPS": float(rps_exp_p.mean()), "RPS_ci95": marg_ci(rps_exp_p, boot_idx),
                "CE": float(ce_exp_p.mean()), "TVD_not_proper": float(tvd_exp_p.mean()),
                "Spearman": rho_exp,
                "gain_vs_CONST": float(gain_const_exp.mean()), "gain_vs_CONST_sim95": ci_const_exp_sim,
                "gain_vs_LENGTH": float(gain_len_exp.mean()), "gain_vs_LENGTH_sim95": ci_len_exp_sim,
                "gain_vs_SURFACE": float(gain_surf_exp.mean()), "gain_vs_SURFACE_marg95": marg_ci(gain_surf_exp, boot_idx),
            },
            "generated_switches": {
                "label_exchange_rate": float(sw_obs.mean()),
                "identical_repeat_rate": float(rep_obs.mean()),
                "excess_label_minus_repeat_lo": float(sw_lo.mean()),
                "excess_label_minus_repeat_hi": float(sw_hi.mean()),
                "excess_sim95": [sw_sim_lo, sw_sim_hi],
                "position_swap_rate": float(pos_sw_obs.mean()),
                "instruction_swap_rate": float(ins_sw_obs.mean()),
                "two_order_margin_label_flips": f"{two_ord_label_flips}/{two_ord_label_total}",
                "two_order_margin_label_flip_rate": float(two_ord_label_flips / max(two_ord_label_total, 1)),
            },
            "high_gap_mitigation": {
                "n_high_gap_prompts": len(hg_1call_err),
                "err_1call": float(np.mean(hg_1call_err)),
                "err_2order_margin": float(np.mean(hg_2ord_err)),
                "err_4way_sym_margin": float(np.mean(hg_4way_err)),
            },
            "passes_joint_modal": bool(passes_joint),
            "passes_joint_expected": bool((ci_const_exp_sim[0] > 0.0) and (ci_len_exp_sim[0] > 0.0) and (sw_sim_lo > 0.10)),
        }

    verdict = "SUPPORTED" if (n_pass_joint >= 3 and gemma_pass) else ("PARTIAL" if n_pass_joint >= 1 else "FALSIFIED")
    n_pass_exp = sum(1 for v in results_by_model.values() if v["passes_joint_expected"])

    summary = {
        "exp": "53", "date": "2026-12-27",
        "baselines": baselines_summary,
        "models": results_by_model,
        "n_pass_joint_modal": f"{n_pass_joint}/5",
        "n_pass_joint_expected": f"{n_pass_exp}/5",
        "gemma_pass_modal": gemma_pass,
        "verdict_H53_joint_multifamily": verdict,
        "elapsed_s": round(time.time() - t0, 2),
    }
    (RES / "summary_exp53.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    make_figure(summary)
    print(json.dumps({
        "verdict_H53": verdict,
        "pass_modal": f"{n_pass_joint}/5",
        "pass_expected": f"{n_pass_exp}/5",
        "models": {
            k: {
                "dCONST": round(v["modal_rating"]["gain_vs_CONST"], 4),
                "dLEN_sim95": [round(x, 4) for x in v["modal_rating"]["gain_vs_LENGTH_sim95"]],
                "dSURF": round(v["modal_rating"]["gain_vs_SURFACE"], 4),
                "sw_exc_pp": round(100 * v["generated_switches"]["excess_label_minus_repeat_lo"], 2),
                "sw_sim95_pp": [round(100 * x, 2) for x in v["generated_switches"]["excess_sim95"]],
                "valid": v["choice_valid_count"],
                "joint_modal": v["passes_joint_modal"],
                "joint_exp": v["passes_joint_expected"],
            } for k, v in results_by_model.items()
        }
    }, indent=2))


def make_figure(summary):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    names = [lbl for _, lbl in MODELS]
    x = np.arange(len(names))

    # Panel A: RPS gains over CONST and LENGTH (simultaneous 95% CIs)
    ax = axes[0]
    gc = [summary["models"][n]["modal_rating"]["gain_vs_CONST"] for n in names]
    gc_lo = [gc[i] - summary["models"][names[i]]["modal_rating"]["gain_vs_CONST_sim95"][0] for i in range(len(names))]
    gc_hi = [summary["models"][names[i]]["modal_rating"]["gain_vs_CONST_sim95"][1] - gc[i] for i in range(len(names))]

    gl = [summary["models"][n]["modal_rating"]["gain_vs_LENGTH"] for n in names]
    gl_lo = [gl[i] - summary["models"][names[i]]["modal_rating"]["gain_vs_LENGTH_sim95"][0] for i in range(len(names))]
    gl_hi = [summary["models"][names[i]]["modal_rating"]["gain_vs_LENGTH_sim95"][1] - gl[i] for i in range(len(names))]

    w = 0.34
    ax.bar(x - w / 2, gc, w, yerr=[gc_lo, gc_hi], capsize=3, color="#2980b9", edgecolor="black", label="vs. Constant (sim. 95% CI)")
    ax.bar(x + w / 2, gl, w, yerr=[gl_lo, gl_hi], capsize=3, color="#27ae60", edgecolor="black", label="vs. Length (sim. 95% CI)")
    ax.axhline(0.0, color="black", lw=1.0)
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=18, ha="right", fontsize=8.5)
    ax.set_ylabel("Held-out RPS improvement (higher = better)", fontsize=9)
    ax.set_title("A. Unseen HelpSteer2 (n=400): Proper-Score Gains", fontsize=10, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8, loc="upper right")

    # Panel B: Generated label-exchange switch excess over repeats (sim. 95% CI)
    ax2 = axes[1]
    sw = [100 * summary["models"][n]["generated_switches"]["excess_label_minus_repeat_lo"] for n in names]
    sw_lo = [sw[i] - 100 * summary["models"][names[i]]["generated_switches"]["excess_sim95"][0] for i in range(len(names))]
    sw_hi = [100 * summary["models"][names[i]]["generated_switches"]["excess_sim95"][1] - sw[i] for i in range(len(names))]
    two_f = [100 * summary["models"][n]["generated_switches"]["two_order_margin_label_flip_rate"] for n in names]

    ax2.bar(x - w / 2, sw, w, yerr=[sw_lo, sw_hi], capsize=3, color="#c0392b", edgecolor="black", label="1-call label switch excess (sim. 95% CI)")
    ax2.bar(x + w / 2, two_f, w, color="#e67e22", edgecolor="black", label="2-order margin label flips")
    ax2.axhline(10.0, ls="--", color="black", lw=1.0, label="Preregistered >10 pp cutoff")
    ax2.set_xticks(x)
    ax2.set_xticklabels(names, rotation=18, ha="right", fontsize=8.5)
    ax2.set_ylabel("Label-exchange instability (%)", fontsize=9)
    ax2.set_title("B. Same 400 Prompts: Generated Choice Instability", fontsize=10, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=7.5, loc="upper left")

    fig.tight_layout()
    fig.savefig(FIG / "fig_exp53_multifamily_joint.pdf", bbox_inches="tight")
    fig.savefig(RES / "fig_exp53_multifamily_joint.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    analyze()
