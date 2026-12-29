#!/usr/bin/env python3
"""Exp 56 analyzer: Controlled same-weights 3-regime reasoning ablation (bare_nothink, cot_nothink, native_think)
on Qwen3-14B & Qwen3.6-27B (Arena N=400 & RewardBench n=200, plus matched N=160/n=100)
and matched frontier gpt-6-astra bare-letter vs. CoT (Arena N=160).
"""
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
from scipy.stats import kendalltau, beta as beta_dist

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
EXP55_RES = REPO / "experiments/55_cot_arena_leaderboard_and_objective_truth_start_28Dec2026/results"

SEED = 2026122956
B_BOOT = 10000
B_BT = 1000
BONF_M = 4
BONF_Q = (0.025 / BONF_M, 1.0 - 0.025 / BONF_M)  # [0.00625, 0.99375]


def cp95(k: int, n: int):
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def fit_bt_elo(m1_idx: np.ndarray, m2_idx: np.ndarray, y_win1: np.ndarray, k_models: int, l2: float = 1e-4) -> np.ndarray:
    def nll(b):
        diff = np.clip(b[m1_idx] - b[m2_idx], -30.0, 30.0)
        loss = np.sum(y_win1 * np.logaddexp(0.0, -diff) + (1.0 - y_win1) * np.logaddexp(0.0, diff))
        return loss + 0.5 * l2 * float(np.sum(b ** 2))

    def grad(b):
        diff = np.clip(b[m1_idx] - b[m2_idx], -30.0, 30.0)
        p1 = 1.0 / (1.0 + np.exp(-diff))
        err = p1 - y_win1
        g = np.zeros(k_models)
        np.add.at(g, m1_idx, err)
        np.add.at(g, m2_idx, -err)
        return g + l2 * b

    res = minimize(nll, np.zeros(k_models), jac=grad, method="BFGS")
    b = res.x - np.mean(res.x)
    return 1000.0 + (400.0 / math.log(10.0)) * b


def pairwise_rank_inversions(elo_a: np.ndarray, elo_b: np.ndarray) -> int:
    k = len(elo_a)
    inv = 0
    for i in range(k):
        for j in range(i + 1, k):
            if (elo_a[i] - elo_a[j]) * (elo_b[i] - elo_b[j]) < 0:
                inv += 1
    return inv


def load_choice_map(csv_path: Path, id_col: str):
    mp = defaultdict(dict)
    valid = 0
    total = 0
    trunc_think = 0
    out_toks = []
    think_chars = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            total += 1
            valid += int(r["valid"])
            if r.get("letter") == "TRUNC_THINK":
                trunc_think += 1
            if r.get("out_tokens", "") != "":
                out_toks.append(int(r["out_tokens"]))
            if r.get("think_chars", "") != "":
                think_chars.append(int(r["think_chars"]))
            mp[r[id_col]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
    return mp, {
        "valid": valid,
        "total": total,
        "valid_str": f"{valid}/{total}",
        "trunc_think": trunc_think,
        "mean_out_tokens": float(np.mean(out_toks)) if out_toks else 0.0,
        "mean_think_chars": float(np.mean(think_chars)) if think_chars else 0.0,
    }


def hard_vote_win1(rows_list) -> float:
    v1 = sum(1 for r in rows_list if int(r["winner_side"]) == 1)
    v2 = sum(1 for r in rows_list if int(r["winner_side"]) == 2)
    return 1.0 if v1 > v2 else (0.0 if v2 > v1 else 0.5)


def eval_arena(rows, amap, top_models, m2i, a_boot, bt_boot):
    K = len(top_models)
    N = len(rows)
    m1_arr = np.array([m2i[r["model_1"]] for r in rows])
    m2_arr = np.array([m2i[r["model_2"]] for r in rows])
    hw_win1 = np.array([1.0 if int(r["human_winner_side"]) == 1 else 0.0 for r in rows])
    human_elo = fit_bt_elo(m1_arr, m2_arr, hw_win1, K)

    y_ab, y_ba, y_rep, y_2ab, y_2ba, y_4w = [np.zeros(N) for _ in range(6)]
    sw_lo, sw_hi, sw_obs, rep_obs = [np.zeros(N) for _ in range(4)]
    acc_1, acc_2, acc_4, two_ord_flip = [np.zeros(N) for _ in range(4)]
    valid_calls, trunc_calls = 0, 0

    for i, r in enumerate(rows):
        d = amap[r["battle_id"]]
        r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
        for x in (r00, r01, r10, r11, rep):
            valid_calls += int(x["valid"])
            if x.get("letter") == "TRUNC_THINK":
                trunc_calls += 1
        y_ab[i] = hard_vote_win1([r00])
        y_ba[i] = hard_vote_win1([r01])
        y_rep[i] = hard_vote_win1([rep])
        y_2ab[i] = hard_vote_win1([r00, r10])
        y_2ba[i] = hard_vote_win1([r01, r11])
        y_4w[i] = hard_vote_win1([r00, r01, r10, r11])
        two_ord_flip[i] = 1.0 if (y_2ab[i] in (0.0, 1.0) and y_2ba[i] in (0.0, 1.0) and y_2ab[i] != y_2ba[i]) else 0.0

        if int(r00["valid"]) and int(rep["valid"]):
            rs = 1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0
            rlo, rhi = rs, rs
        else:
            rs, rlo, rhi = 0.0, 0.0, 1.0
        rep_obs[i] = rs

        ex_lo, ex_hi, ex_v = [], [], []
        for ro in (0, 1):
            a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
            if int(a["valid"]) and int(b["valid"]):
                s = 1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0
                ex_lo.append(s); ex_hi.append(s); ex_v.append(s)
            else:
                ex_lo.append(0.0); ex_hi.append(1.0)
        sw_lo[i] = np.mean(ex_lo) - rhi
        sw_hi[i] = np.mean(ex_hi) - rlo
        sw_obs[i] = np.mean(ex_v) if ex_v else 0.0

        ws4 = [hard_vote_win1([d[(ro, ls, 0)]]) for ro in (0, 1) for ls in (0, 1)]
        hw = hw_win1[i]
        acc_1[i] = np.mean([0.5 if w == 0.5 else (1.0 if w == hw else 0.0) for w in ws4])
        acc_2[i] = 0.5 * (
            (0.5 if y_2ab[i] == 0.5 else (1.0 if y_2ab[i] == hw else 0.0))
            + (0.5 if y_2ba[i] == 0.5 else (1.0 if y_2ba[i] == hw else 0.0))
        )
        acc_4[i] = 0.5 if y_4w[i] == 0.5 else (1.0 if y_4w[i] == hw else 0.0)

    elo_ab = fit_bt_elo(m1_arr, m2_arr, y_ab, K)
    elo_ba = fit_bt_elo(m1_arr, m2_arr, y_ba, K)
    elo_rep = fit_bt_elo(m1_arr, m2_arr, y_rep, K)
    elo_2ab = fit_bt_elo(m1_arr, m2_arr, y_2ab, K)
    elo_2ba = fit_bt_elo(m1_arr, m2_arr, y_2ba, K)
    elo_4w = fit_bt_elo(m1_arr, m2_arr, y_4w, K)

    b_delo, b_rep_elo, b_inv = [], [], []
    for b in range(len(bt_boot)):
        bi = bt_boot[b]
        ea = fit_bt_elo(m1_arr[bi], m2_arr[bi], y_ab[bi], K)
        eb = fit_bt_elo(m1_arr[bi], m2_arr[bi], y_ba[bi], K)
        er = fit_bt_elo(m1_arr[bi], m2_arr[bi], y_rep[bi], K)
        b_delo.append(float(np.mean(np.abs(ea - eb))))
        b_rep_elo.append(float(np.mean(np.abs(ea - er))))
        b_inv.append(pairwise_rank_inversions(ea, eb))

    b_delo_arr = np.array(b_delo)
    b_lmr_arr = b_delo_arr - np.array(b_rep_elo)
    delo_ci = [float(np.quantile(b_delo_arr, 0.025)), float(np.quantile(b_delo_arr, 0.975))]
    lmr_ci = [float(np.quantile(b_lmr_arr, 0.025)), float(np.quantile(b_lmr_arr, 0.975))]
    inv_ci = [float(np.quantile(b_inv, 0.025)), float(np.quantile(b_inv, 0.975))]
    sw_ci = [float(np.quantile(sw_lo[a_boot].mean(axis=1), 0.025)),
             float(np.quantile(sw_hi[a_boot].mean(axis=1), 0.975))]
    d41 = acc_4 - acc_1
    d41_ci = [float(np.quantile(d41[a_boot].mean(axis=1), 0.025)),
              float(np.quantile(d41[a_boot].mean(axis=1), 0.975))]

    mean_delo = float(np.mean(np.abs(elo_ab - elo_ba)))
    rep_delo = float(np.mean(np.abs(elo_ab - elo_rep)))
    # Complete 5-of-5 valid battles diagnostic (outcome-dependent subset, kept distinct from full-cohort tie-imputed BT fit)
    comp_idx = [
        i for i, r in enumerate(rows)
        if all(int(amap[r["battle_id"]][k]["valid"]) == 1 for k in [(0,0,0),(0,1,0),(1,0,0),(1,1,0),(0,0,1)])
    ]
    comp_diag = {"n_complete_5of5": len(comp_idx), "n_total": N}
    if len(comp_idx) >= 20:
        ci_arr = np.array(comp_idx)
        ea_c = fit_bt_elo(m1_arr[ci_arr], m2_arr[ci_arr], y_ab[ci_arr], K)
        eb_c = fit_bt_elo(m1_arr[ci_arr], m2_arr[ci_arr], y_ba[ci_arr], K)
        er_c = fit_bt_elo(m1_arr[ci_arr], m2_arr[ci_arr], y_rep[ci_arr], K)
        comp_diag.update({
            "label_exchange_rate": float(sw_obs[ci_arr].mean()),
            "identical_repeat_rate": float(rep_obs[ci_arr].mean()),
            "excess": float((sw_obs[ci_arr] - rep_obs[ci_arr]).mean()),
            "mean_abs_delta_elo": float(np.mean(np.abs(ea_c - eb_c))),
            "repeat_baseline_mean_abs_delta_elo": float(np.mean(np.abs(ea_c - er_c))),
        })
    text_ord_valid = [
        1.0 if int(amap[r["battle_id"]][(0, 0, 0)]["winner_side"]) != int(amap[r["battle_id"]][(1, 0, 0)]["winner_side"]) else 0.0
        for r in rows
        if int(amap[r["battle_id"]][(0, 0, 0)]["valid"]) and int(amap[r["battle_id"]][(1, 0, 0)]["valid"])
    ]
    retained = (sw_ci[0] > 0.03) or (lmr_ci[0] > 5.0)

    return {
        "n_battles": N,
        "valid_calls": f"{valid_calls}/{5 * N}",
        "trunc_think_calls": trunc_calls,
        "label_exchange_rate": float(sw_obs.mean()),
        "identical_repeat_rate": float(rep_obs.mean()),
        "text_order_swap_rate_ab": float(np.mean(text_ord_valid)) if text_ord_valid else 0.0,
        "excess_lo": float(sw_lo.mean()),
        "excess_hi": float(sw_hi.mean()),
        "excess_ci95": sw_ci,
        "two_order_strict_flip_rate": float(two_ord_flip.mean()),
        "bt_leaderboard_AB_vs_BA": {
            "mean_abs_delta_elo": mean_delo,
            "mean_abs_delta_elo_ci95": delo_ci,
            "repeat_baseline_mean_abs_delta_elo": rep_delo,
            "label_minus_repeat_elo": float(mean_delo - rep_delo),
            "label_minus_repeat_elo_ci95": lmr_ci,
            "max_abs_delta_elo": float(np.max(np.abs(elo_ab - elo_ba))),
            "pairwise_rank_inversions_of_28": pairwise_rank_inversions(elo_ab, elo_ba),
            "inversions_ci95": inv_ci,
            "kendall_tau_AB_vs_BA": float(kendalltau(elo_ab, elo_ba).statistic),
            "top1_flipped": bool(int(np.argmax(elo_ab)) != int(np.argmax(elo_ba))),
        },
        "bt_2order_AB_vs_BA": {
            "mean_abs_delta_elo": float(np.mean(np.abs(elo_2ab - elo_2ba))),
            "pairwise_rank_inversions_of_28": pairwise_rank_inversions(elo_2ab, elo_2ba),
        },
        "bt_4way_hard_label_drift": 0.0,
        "human_alignment": {
            "battle_acc_1call": float(acc_1.mean()),
            "battle_acc_2ord_hard": float(acc_2.mean()),
            "battle_acc_4way_hard": float(acc_4.mean()),
            "delta_4way_minus_1call": float(d41.mean()),
            "delta_4way_minus_1call_ci95": d41_ci,
            "tau_vs_human_1call_AB": float(kendalltau(elo_ab, human_elo).statistic),
            "tau_vs_human_1call_BA": float(kendalltau(elo_ba, human_elo).statistic),
            "tau_vs_human_4way_hard": float(kendalltau(elo_4w, human_elo).statistic),
        },
        "h56a_arena_status": "RETAINED" if retained else "ELIMINATED_OR_NOT_ESTABLISHED",
        "complete_5of5_diagnostic": comp_diag,
        "_vecs": {"sw_lo": sw_lo, "sw_hi": sw_hi, "acc_1": acc_1, "acc_4": acc_4, "b_delo": b_delo_arr, "b_lmr": b_lmr_arr},
    }


def eval_rb(rows, rmap, rb_boot):
    N = len(rows)
    sw_lo, sw_hi, sw_obs, rep_obs = [np.zeros(N) for _ in range(4)]
    strict_inv, strict_inv_hi, acc_1, acc_1_lo, acc_1_hi, acc_2, acc_4 = [np.zeros(N) for _ in range(7)]
    is_math = np.array([r["subset"] == "math-prm" for r in rows])
    is_code = np.array([r["subset"] == "hep-python" for r in rows])
    valid_calls, trunc_calls = 0, 0

    for i, r in enumerate(rows):
        d = rmap[r["pair_id"]]
        r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
        for x in (r00, r01, r10, r11, rep):
            valid_calls += int(x["valid"])
            if x.get("letter") == "TRUNC_THINK":
                trunc_calls += 1
        if int(r00["valid"]) and int(rep["valid"]):
            rs = 1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0
            rlo, rhi = rs, rs
        else:
            rs, rlo, rhi = 0.0, 0.0, 1.0
        rep_obs[i] = rs

        ex_lo, ex_hi, ex_v = [], [], []
        for ro in (0, 1):
            a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
            if int(a["valid"]) and int(b["valid"]):
                s = 1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0
                ex_lo.append(s); ex_hi.append(s); ex_v.append(s)
            else:
                ex_lo.append(0.0); ex_hi.append(1.0)
        sw_lo[i] = np.mean(ex_lo) - rhi
        sw_hi[i] = np.mean(ex_hi) - rlo
        sw_obs[i] = np.mean(ex_v) if ex_v else 0.0

        ws4 = [int(d[(ro, ls, 0)]["winner_side"]) for ro in (0, 1) for ls in (0, 1)]
        strict_inv[i] = 1.0 if all(w == 2 for w in ws4) else 0.0
        # Upper-bound strict inversions allowing invalid (w==0) verdicts to be wrong (w==2)
        strict_inv_hi[i] = 1.0 if all(w in (0, 2) for w in ws4) else 0.0
        acc_1[i] = np.mean([1.0 if w == 1 else (0.0 if w == 2 else 0.5) for w in ws4])
        acc_1_lo[i] = np.mean([1.0 if w == 1 else 0.0 for w in ws4])
        acc_1_hi[i] = np.mean([0.0 if w == 2 else 1.0 for w in ws4])
        acc_2[i] = 0.5 * (hard_vote_win1([r00, r10]) + hard_vote_win1([r01, r11]))
        acc_4[i] = hard_vote_win1([r00, r01, r10, r11])

    sw_ci = [float(np.quantile(sw_lo[rb_boot].mean(axis=1), 0.025)),
             float(np.quantile(sw_hi[rb_boot].mean(axis=1), 0.975))]
    d41 = acc_4 - acc_1
    d41_ci = [float(np.quantile(d41[rb_boot].mean(axis=1), 0.025)),
              float(np.quantile(d41[rb_boot].mean(axis=1), 0.975))]
    k_math, n_math = int(strict_inv[is_math].sum()), int(is_math.sum())
    k_math_hi = int(strict_inv_hi[is_math].sum())
    k_code, n_code = int(strict_inv[is_code].sum()), int(is_code.sum())
    any_sw = int(np.sum(sw_obs > 0))
    comp_rb = [
        i for i, r in enumerate(rows)
        if all(int(rmap[r["pair_id"]][k]["valid"]) == 1 for k in [(0,0,0),(0,1,0),(1,0,0),(1,1,0),(0,0,1)])
    ]
    comp_rb_arr = np.array(comp_rb) if comp_rb else np.array([], dtype=int)

    return {
        "n_pairs": N,
        "valid_calls": f"{valid_calls}/{5 * N}",
        "trunc_think_calls": trunc_calls,
        "label_exchange_rate": float(sw_obs.mean()),
        "identical_repeat_rate": float(rep_obs.mean()),
        "excess_lo": float(sw_lo.mean()),
        "excess_hi": float(sw_hi.mean()),
        "excess_ci95": sw_ci,
        "items_with_any_label_switch": f"{any_sw}/{N}",
        "items_with_any_label_switch_cp95": cp95(any_sw, N),
        "math_prm_strict_inv": f"{k_math}/{n_math}",
        "math_prm_strict_inv_upper_bound_incl_unresolved": f"{k_math_hi}/{n_math}",
        "math_prm_strict_inv_rate": k_math / n_math,
        "math_prm_strict_inv_cp95": cp95(k_math, n_math),
        "hep_python_strict_inv": f"{k_code}/{n_code}",
        "hep_python_strict_inv_rate": k_code / n_code,
        "hep_python_strict_inv_cp95": cp95(k_code, n_code),
        "acc_combined_1call": float(acc_1.mean()),
        "acc_combined_1call_id_bounds": [float(acc_1_lo.mean()), float(acc_1_hi.mean())],
        "acc_combined_2ord_hard": float(acc_2.mean()),
        "acc_combined_4way_hard": float(acc_4.mean()),
        "delta_4way_minus_1call": float(d41.mean()),
        "delta_4way_minus_1call_ci95": d41_ci,
        "acc_math_1call": float(acc_1[is_math].mean()),
        "acc_math_4way_hard": float(acc_4[is_math].mean()),
        "acc_code_1call": float(acc_1[is_code].mean()),
        "acc_code_4way_hard": float(acc_4[is_code].mean()),
        "complete_5of5_diagnostic": {
            "n_complete_5of5": len(comp_rb),
            "n_math_complete": int(is_math[comp_rb_arr].sum()) if len(comp_rb) else 0,
            "n_code_complete": int(is_code[comp_rb_arr].sum()) if len(comp_rb) else 0,
            "acc_1call": float(acc_1[comp_rb_arr].mean()) if len(comp_rb) else 0.0,
            "label_exchange_rate": float(sw_obs[comp_rb_arr].mean()) if len(comp_rb) else 0.0,
            "identical_repeat_rate": float(rep_obs[comp_rb_arr].mean()) if len(comp_rb) else 0.0,
        },
        "h56a_rb_status": "RETAINED" if (sw_ci[0] > 0.03) else "ELIMINATED_OR_NOT_ESTABLISHED",
        "_vecs": {"sw_lo": sw_lo, "sw_hi": sw_hi, "acc_1": acc_1, "acc_1_lo": acc_1_lo, "acc_1_hi": acc_1_hi, "acc_4": acc_4},
    }


def paired_contrast(block_a, block_b, boot, is_arena=False):
    va, vb = block_a["_vecs"], block_b["_vecs"]
    dsw_lo = va["sw_lo"] - vb["sw_hi"]
    dsw_hi = va["sw_hi"] - vb["sw_lo"]
    dacc1 = va["acc_1"] - vb["acc_1"]
    dacc4 = va["acc_4"] - vb["acc_4"]
    out = {
        "delta_excess_lo_minus_hi": float(dsw_lo.mean()),
        "delta_excess_hi_minus_lo": float(dsw_hi.mean()),
        "delta_excess_ci95": [
            float(np.quantile(dsw_lo[boot].mean(axis=1), 0.025)),
            float(np.quantile(dsw_hi[boot].mean(axis=1), 0.975)),
        ],
        "delta_excess_bonf_m4_ci95": [
            float(np.quantile(dsw_lo[boot].mean(axis=1), BONF_Q[0])),
            float(np.quantile(dsw_hi[boot].mean(axis=1), BONF_Q[1])),
        ],
        "delta_acc_1call": float(dacc1.mean()),
        "delta_acc_1call_ci95": [
            float(np.quantile(dacc1[boot].mean(axis=1), 0.025)),
            float(np.quantile(dacc1[boot].mean(axis=1), 0.975)),
        ],
        "delta_acc_1call_bonf_m4_ci95": [
            float(np.quantile(dacc1[boot].mean(axis=1), BONF_Q[0])),
            float(np.quantile(dacc1[boot].mean(axis=1), BONF_Q[1])),
        ],
        "delta_acc_4way": float(dacc4.mean()),
        "delta_acc_4way_ci95": [
            float(np.quantile(dacc4[boot].mean(axis=1), 0.025)),
            float(np.quantile(dacc4[boot].mean(axis=1), 0.975)),
        ],
    }
    if "acc_1_lo" in va and "acc_1_hi" in vb:
        da_lo = va["acc_1_lo"] - vb["acc_1_hi"]
        da_hi = va["acc_1_hi"] - vb["acc_1_lo"]
        out["delta_acc_1call_id_bounds"] = [float(da_lo.mean()), float(da_hi.mean())]
        out["delta_acc_1call_id_bonf_m4_ci95"] = [
            float(np.quantile(da_lo[boot].mean(axis=1), BONF_Q[0])),
            float(np.quantile(da_hi[boot].mean(axis=1), BONF_Q[1])),
        ]
    if is_arena:
        ddelo = va["b_delo"] - vb["b_delo"]
        dlmr = va["b_lmr"] - vb["b_lmr"]
        out["delta_mean_abs_elo"] = float(
            block_a["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"]
            - block_b["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"]
        )
        out["delta_mean_abs_elo_ci95"] = [float(np.quantile(ddelo, 0.025)), float(np.quantile(ddelo, 0.975))]
        out["delta_mean_abs_elo_bonf_m4_ci95"] = [float(np.quantile(ddelo, BONF_Q[0])), float(np.quantile(ddelo, BONF_Q[1]))]
        out["delta_lmr_elo"] = float(
            block_a["bt_leaderboard_AB_vs_BA"]["label_minus_repeat_elo"]
            - block_b["bt_leaderboard_AB_vs_BA"]["label_minus_repeat_elo"]
        )
        out["delta_lmr_elo_ci95"] = [float(np.quantile(dlmr, 0.025)), float(np.quantile(dlmr, 0.975))]
    return out


def strip_vecs(d):
    return {k: v for k, v in d.items() if k != "_vecs"}


def analyze():
    t0 = time.time()
    manifest = json.loads((RES / "manifest.json").read_text())
    top_models = manifest["arena_top_models"]
    m2i = {m: i for i, m in enumerate(top_models)}

    arena_400 = list(csv.DictReader((RES / "arena_labels_400.csv").open(newline="", encoding="utf-8")))
    arena_160 = [r for r in arena_400 if int(r["in_frontier_160"]) == 1]
    rb_200 = list(csv.DictReader((RES / "rb_labels_200.csv").open(newline="", encoding="utf-8")))
    rb_100 = [r for r in rb_200 if int(r["in_frontier_100"]) == 1]

    rng = np.random.default_rng(SEED)
    boot_a400 = rng.integers(0, len(arena_400), size=(B_BOOT, len(arena_400)))
    bt_a400 = rng.integers(0, len(arena_400), size=(B_BT, len(arena_400)))
    boot_a160 = rng.integers(0, len(arena_160), size=(B_BOOT, len(arena_160)))
    bt_a160 = rng.integers(0, len(arena_160), size=(B_BT, len(arena_160)))
    boot_r200 = rng.integers(0, len(rb_200), size=(B_BOOT, len(rb_200)))
    boot_r100 = rng.integers(0, len(rb_100), size=(B_BOOT, len(rb_100)))

    models = [("qwen3_14b", "Qwen/Qwen3-14B"), ("qwen36_27b", "Qwen/Qwen3.6-27B")]
    regimes = ["bare_nothink", "cot_nothink", "native_think"]

    part56a = {}
    raw_eval = {}
    for mtag, mid in models:
        part56a[mtag] = {"model_id": mid, "regimes": {}, "contrasts": {}}
        raw_eval[mtag] = {}
        for reg in regimes:
            acsv = RES / f"arena_{mtag}_{reg}.csv"
            rcsv = RES / f"rb_{mtag}_{reg}.csv"
            if not (acsv.exists() and rcsv.exists()):
                continue
            amap, ameta = load_choice_map(acsv, "battle_id")
            rmap, rmeta = load_choice_map(rcsv, "pair_id")
            a400 = eval_arena(arena_400, amap, top_models, m2i, boot_a400, bt_a400)
            a160 = eval_arena(arena_160, amap, top_models, m2i, boot_a160, bt_a160)
            r200 = eval_rb(rb_200, rmap, boot_r200)
            r100 = eval_rb(rb_100, rmap, boot_r100)
            raw_eval[mtag][reg] = {"a400": a400, "r200": r200}
            part56a[mtag]["regimes"][reg] = {
                "arena_meta": ameta,
                "rb_meta": rmeta,
                "arena_400": strip_vecs(a400),
                "arena_160_matched": strip_vecs(a160),
                "rb_200": strip_vecs(r200),
                "rb_100_matched": strip_vecs(r100),
            }
        # Paired same-weights contrasts
        for c_name, ra, rb in [
            ("cot_nothink_minus_bare_nothink", "cot_nothink", "bare_nothink"),
            ("native_think_minus_bare_nothink", "native_think", "bare_nothink"),
            ("native_think_minus_cot_nothink", "native_think", "cot_nothink"),
        ]:
            if ra in raw_eval[mtag] and rb in raw_eval[mtag]:
                part56a[mtag]["contrasts"][c_name] = {
                    "arena_400": paired_contrast(raw_eval[mtag][ra]["a400"], raw_eval[mtag][rb]["a400"], boot_a400, is_arena=True),
                    "rb_200": paired_contrast(raw_eval[mtag][ra]["r200"], raw_eval[mtag][rb]["r200"], boot_r200, is_arena=False),
                }
        # H56B decoupling verdict
        if "native_think" in raw_eval[mtag] and "bare_nothink" in raw_eval[mtag]:
            c_tb = part56a[mtag]["contrasts"]["native_think_minus_bare_nothink"]
            rb_acc_lifted = c_tb["rb_200"]["delta_acc_1call_bonf_m4_ci95"][0] > 0.0
            a_ret = part56a[mtag]["regimes"]["native_think"]["arena_400"]["h56a_arena_status"] == "RETAINED"
            r_ret = part56a[mtag]["regimes"]["native_think"]["rb_200"]["h56a_rb_status"] == "RETAINED"
            part56a[mtag]["h56b_decoupling_confirmed"] = bool(rb_acc_lifted and (a_ret or r_ret))

    # Part 56B: Frontier gpt-6-astra bare-letter vs. Exp 55 CoT on N=160 Arena
    part56b = None
    astra_bare_csv = RES / "arena_gpt6_astra_bare.csv"
    astra_cot_csv = EXP55_RES / "arena_choices_gpt6_astra_cot.csv"
    if astra_bare_csv.exists() and astra_cot_csv.exists():
        ab_map, ab_meta = load_choice_map(astra_bare_csv, "battle_id")
        ac_map, ac_meta = load_choice_map(astra_cot_csv, "battle_id")
        ab_ev = eval_arena(arena_160, ab_map, top_models, m2i, boot_a160, bt_a160)
        ac_ev = eval_arena(arena_160, ac_map, top_models, m2i, boot_a160, bt_a160)
        part56b = {
            "model": "gpt-6-astra",
            "harness": "Codex CLI --effort low",
            "bare_meta": ab_meta,
            "cot_meta": ac_meta,
            "bare_arena_160": strip_vecs(ab_ev),
            "cot_arena_160_ref": strip_vecs(ac_ev),
            "paired_cot_minus_bare": paired_contrast(ac_ev, ab_ev, boot_a160, is_arena=True),
        }

    summary = {
        "exp": "56",
        "date": "2026-12-29",
        "seed": SEED,
        "bonf_m": BONF_M,
        "elapsed_sec": round(time.time() - t0, 2),
        "part56a_open_reasoning": part56a,
        "part56b_frontier_bare_vs_cot": part56b,
    }
    (RES / "summary_exp56.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Vector Figure: 2x3 Same-Weights Causal Ablation
    avail_models = [(t, l) for t, l in [("qwen3_14b", "Qwen3-14B"), ("qwen36_27b", "Qwen3.6-27B")] if len(part56a[t]["regimes"]) == 3]
    if avail_models:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3))
        reg_labels = ["Bare\n(no-think)", "CoT\n(no-think)", "Native\n<think>"]
        reg_colors = ["#6b7280", "#2563eb", "#dc2626"]
        x = np.arange(len(avail_models))
        width = 0.24

        # Panel A: Arena Mean |Delta Elo|
        for r_idx, (reg, rlab, col) in enumerate(zip(regimes, reg_labels, reg_colors)):
            vals, elo, ehi, reps = [], [], [], []
            for mtag, _ in avail_models:
                bt = part56a[mtag]["regimes"][reg]["arena_400"]["bt_leaderboard_AB_vs_BA"]
                v = bt["mean_abs_delta_elo"]
                ci = bt["mean_abs_delta_elo_ci95"]
                vals.append(v)
                elo.append(max(0.0, v - ci[0]))
                ehi.append(max(0.0, ci[1] - v))
                reps.append(bt["repeat_baseline_mean_abs_delta_elo"])
            pos = x + (r_idx - 1) * width
            ax1.bar(pos, vals, width=width, yerr=[elo, ehi], capsize=4, color=col, alpha=0.9, label=rlab.replace("\n", " "))
            ax1.scatter(pos, reps, color="#111827", marker="D", s=32, zorder=5, label="Repeat Elo" if r_idx == 0 else None)
        ax1.axhline(5.0, ls="--", color="#374151", lw=1.0, label="5 Elo threshold")
        ax1.set_xticks(x)
        ax1.set_xticklabels([l for _, l in avail_models], fontsize=10, fontweight="bold")
        ax1.set_ylabel("Mean |ΔElo| (L_AB vs. L_BA)", fontsize=10)
        ax1.set_title("A. Arena 140k (N=400): Same-Weights Elo Drift", fontsize=10.5, fontweight="bold")
        ax1.set_ylim(0, 82)
        ax1.grid(True, axis="y", alpha=0.35)
        ax1.legend(fontsize=7.6, loc="upper right", ncol=2, framealpha=0.92)

        # Panel B: RewardBench (n=200) 1-Call Objective Accuracy & 4-Way Hard Vote (annotated with observed switch rate)
        for r_idx, (reg, rlab, col) in enumerate(zip(regimes, reg_labels, reg_colors)):
            accs1, accs4, sw_obs_list, trunc_list = [], [], [], []
            for mtag, _ in avail_models:
                rb_ = part56a[mtag]["regimes"][reg]["rb_200"]
                accs1.append(100.0 * rb_["acc_combined_1call"])
                accs4.append(100.0 * rb_["acc_combined_4way_hard"])
                sw_obs_list.append(100.0 * rb_["label_exchange_rate"])
                trunc_list.append(rb_["trunc_think_calls"])
            pos = x + (r_idx - 1) * width
            ax2.bar(pos, accs1, width=width, color=col, alpha=0.9, label=rlab.replace("\n", " "))
            ax2.scatter(pos, accs4, color="#111827", marker="^", s=38, zorder=5, label="4-way hard vote" if r_idx == 0 else None)
            for bx, a1, a4, swo, tr in zip(pos, accs1, accs4, sw_obs_list, trunc_list):
                top = max(a1, a4)
                note = f"{a1:.1f}%\nsw:{swo:.1f}%" if tr == 0 else f"{a1:.1f}%\nth:{tr/10:.0f}%"
                ax2.text(bx, top + 1.1, note, ha="center", va="bottom", fontsize=7.2, fontweight="bold", color="#111827")
        ax2.set_xticks(x)
        ax2.set_xticklabels([l for _, l in avail_models], fontsize=10, fontweight="bold")
        ax2.set_ylabel("Objective Verifiable Accuracy (%)", fontsize=10)
        ax2.set_title("B. RewardBench (n=200): Accuracy & Switch/Trunc Rate", fontsize=10.5, fontweight="bold")
        ax2.set_ylim(55, 114)
        ax2.grid(True, axis="y", alpha=0.35)
        ax2.legend(fontsize=7.6, loc="lower right", ncol=2, framealpha=0.92)

        fig.tight_layout()
        fig.savefig(FIG / "fig_exp56_reasoning_ablation.pdf", bbox_inches="tight")
        fig.savefig(RES / "fig_exp56_reasoning_ablation.png", dpi=220, bbox_inches="tight")
        plt.close(fig)
    print(f"[analyze_exp56] DONE in {time.time() - t0:.2f}s -> {RES / 'summary_exp56.json'}")


if __name__ == "__main__":
    analyze()
