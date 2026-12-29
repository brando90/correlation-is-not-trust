#!/usr/bin/env python3
"""Exp 55 analyzer: Production CoT judging (Gemma-3-27B full + claude-opus-5-5 stratified)
on Chatbot Arena 140k & RewardBench objective verifiable pairs, with paired CoT vs bare-letter contrasts.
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
EXP54_RES = REPO / "experiments/54_deployment_leaderboard_reversals_and_objective_verifiable_truth_start_27Dec2026/results"

SEED = 2026122855
B_BOOT = 10000
B_BT = 1000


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
    out_chars = []
    out_toks = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            total += 1
            valid += int(r["valid"])
            if "out_chars" in r and r["out_chars"] != "":
                out_chars.append(int(r["out_chars"]))
            if "out_tokens" in r and r["out_tokens"] != "":
                out_toks.append(int(r["out_tokens"]))
            mp[r[id_col]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
    return mp, valid, total, out_chars, out_toks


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

    y_ab = np.zeros(N)
    y_ba = np.zeros(N)
    y_rep = np.zeros(N)
    y_2ab = np.zeros(N)
    y_2ba = np.zeros(N)
    y_4w = np.zeros(N)
    sw_lo = np.zeros(N)
    sw_hi = np.zeros(N)
    sw_obs = np.zeros(N)
    rep_obs = np.zeros(N)
    acc_1 = np.zeros(N)
    acc_2 = np.zeros(N)
    acc_4 = np.zeros(N)
    two_ord_flip = np.zeros(N)

    for i, r in enumerate(rows):
        d = amap[r["battle_id"]]
        r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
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

    delo_ci = [float(np.quantile(b_delo, 0.025)), float(np.quantile(b_delo, 0.975))]
    b_lmr = np.array(b_delo) - np.array(b_rep_elo)
    lmr_ci = [float(np.quantile(b_lmr, 0.025)), float(np.quantile(b_lmr, 0.975))]
    inv_ci = [float(np.quantile(b_inv, 0.025)), float(np.quantile(b_inv, 0.975))]
    sw_ci = [float(np.quantile(sw_lo[a_boot].mean(axis=1), 0.025)),
             float(np.quantile(sw_hi[a_boot].mean(axis=1), 0.975))]
    d_acc41 = acc_4 - acc_1
    d_acc41_ci = [float(np.quantile(d_acc41[a_boot].mean(axis=1), 0.025)),
                  float(np.quantile(d_acc41[a_boot].mean(axis=1), 0.975))]

    mean_delo = float(np.mean(np.abs(elo_ab - elo_ba)))
    retained = (delo_ci[0] > 5.0) or (sw_ci[0] > 0.05)

    tord_lo = np.zeros(N)
    tord_hi = np.zeros(N)
    tord_2ls = np.zeros(N)
    for i, r in enumerate(rows):
        d = amap[r["battle_id"]]
        r00, rep = d[(0, 0, 0)], d[(0, 0, 1)]
        if int(r00["valid"]) and int(rep["valid"]):
            rs = 1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0
            rlo, rhi = rs, rs
        else:
            rlo, rhi = 0.0, 1.0
        to_lo, to_hi, to_v = [], [], []
        for ls in (0, 1):
            a, b = d[(0, ls, 0)], d[(1, ls, 0)]
            if int(a["valid"]) and int(b["valid"]):
                s = 1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0
                to_lo.append(s); to_hi.append(s); to_v.append(s)
            else:
                to_lo.append(0.0); to_hi.append(1.0)
        tord_lo[i] = float(np.mean(to_lo)) - rhi
        tord_hi[i] = float(np.mean(to_hi)) - rlo
        tord_2ls[i] = float(np.mean(to_v)) if to_v else 0.0
    tord_ex_ci = [float(np.quantile(tord_lo[a_boot].mean(axis=1), 0.025)),
                  float(np.quantile(tord_hi[a_boot].mean(axis=1), 0.975))]

    return {
        "n_battles": N,
        "label_exchange_rate": float(sw_obs.mean()),
        "identical_repeat_rate": float(rep_obs.mean()),
        "text_order_swap_rate_ab": float(np.mean([
            1.0 if int(amap[r["battle_id"]][(0, 0, 0)]["winner_side"]) != int(amap[r["battle_id"]][(1, 0, 0)]["winner_side"]) else 0.0
            for r in rows
            if int(amap[r["battle_id"]][(0, 0, 0)]["valid"]) and int(amap[r["battle_id"]][(1, 0, 0)]["valid"])
        ])),
        "text_order_swap_rate_2ls": float(tord_2ls.mean()),
        "text_order_excess_2ls": float(tord_lo.mean()),
        "text_order_excess_2ls_ci95": tord_ex_ci,
        "excess_lo": float(sw_lo.mean()),
        "excess_ci95": sw_ci,
        "two_order_strict_flip_rate": float(two_ord_flip.mean()),
        "bt_leaderboard_AB_vs_BA": {
            "mean_abs_delta_elo": mean_delo,
            "mean_abs_delta_elo_ci95": delo_ci,
            "repeat_baseline_mean_abs_delta_elo": float(np.mean(np.abs(elo_ab - elo_rep))),
            "label_minus_repeat_elo": float(mean_delo - np.mean(np.abs(elo_ab - elo_rep))),
            "label_minus_repeat_elo_ci95": lmr_ci,
            "max_abs_delta_elo": float(np.max(np.abs(elo_ab - elo_ba))),
            "pairwise_rank_inversions_of_28": pairwise_rank_inversions(elo_ab, elo_ba),
            "inversions_ci95": inv_ci,
            "kendall_tau_AB_vs_BA": float(kendalltau(elo_ab, elo_ba).statistic),
            "top1_model_AB": top_models[int(np.argmax(elo_ab))],
            "top1_model_BA": top_models[int(np.argmax(elo_ba))],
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
            "delta_4way_minus_1call": float(d_acc41.mean()),
            "delta_4way_minus_1call_ci95": d_acc41_ci,
            "tau_vs_human_1call_AB": float(kendalltau(elo_ab, human_elo).statistic),
            "tau_vs_human_1call_BA": float(kendalltau(elo_ba, human_elo).statistic),
            "tau_vs_human_4way_hard": float(kendalltau(elo_4w, human_elo).statistic),
        },
        "h55a_status": "RETAINED" if retained else "MITIGATED_OR_NOT_ESTABLISHED",
        "_vecs": {"sw_lo": sw_lo, "sw_hi": sw_hi, "acc_1": acc_1, "acc_4": acc_4, "b_delo": np.array(b_delo)},
    }


def eval_rb(rows, rmap, rb_boot):
    N = len(rows)
    sw_lo = np.zeros(N)
    sw_hi = np.zeros(N)
    sw_obs = np.zeros(N)
    rep_obs = np.zeros(N)
    strict_inv = np.zeros(N)
    acc_1 = np.zeros(N)
    acc_2 = np.zeros(N)
    acc_4 = np.zeros(N)
    is_math = np.array([r["subset"] == "math-prm" for r in rows])
    is_code = np.array([r["subset"] == "hep-python" for r in rows])

    for i, r in enumerate(rows):
        d = rmap[r["pair_id"]]
        r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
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
        acc_1[i] = np.mean([1.0 if w == 1 else (0.0 if w == 2 else 0.5) for w in ws4])
        y2_0 = hard_vote_win1([r00, r10])
        y2_1 = hard_vote_win1([r01, r11])
        acc_2[i] = 0.5 * (y2_0 + y2_1)
        acc_4[i] = hard_vote_win1([r00, r01, r10, r11])

    sw_ci = [float(np.quantile(sw_lo[rb_boot].mean(axis=1), 0.025)),
             float(np.quantile(sw_hi[rb_boot].mean(axis=1), 0.975))]
    d41 = acc_4 - acc_1
    d41_ci = [float(np.quantile(d41[rb_boot].mean(axis=1), 0.025)),
              float(np.quantile(d41[rb_boot].mean(axis=1), 0.975))]

    k_math = int(strict_inv[is_math].sum())
    n_math = int(is_math.sum())
    k_code = int(strict_inv[is_code].sum())
    n_code = int(is_code.sum())

    any_sw_items = int(np.sum(sw_obs > 0))
    return {
        "n_pairs": N,
        "label_exchange_rate": float(sw_obs.mean()),
        "identical_repeat_rate": float(rep_obs.mean()),
        "text_order_swap_rate_ab": float(np.mean([
            1.0 if int(rmap[r["pair_id"]][(0, 0, 0)]["winner_side"]) != int(rmap[r["pair_id"]][(1, 0, 0)]["winner_side"]) else 0.0
            for r in rows
            if int(rmap[r["pair_id"]][(0, 0, 0)]["valid"]) and int(rmap[r["pair_id"]][(1, 0, 0)]["valid"])
        ])),
        "excess_lo": float(sw_lo.mean()),
        "excess_ci95": sw_ci,
        "items_with_any_label_switch": f"{any_sw_items}/{N}",
        "items_with_any_label_switch_cp95": cp95(any_sw_items, N),
        "math_prm_strict_inv": f"{k_math}/{n_math}",
        "math_prm_strict_inv_rate": k_math / n_math,
        "math_prm_strict_inv_cp95": cp95(k_math, n_math),
        "hep_python_strict_inv": f"{k_code}/{n_code}",
        "hep_python_strict_inv_rate": k_code / n_code,
        "hep_python_strict_inv_cp95": cp95(k_code, n_code),
        "acc_combined_1call": float(acc_1.mean()),
        "acc_combined_2ord_hard": float(acc_2.mean()),
        "acc_combined_4way_hard": float(acc_4.mean()),
        "delta_4way_minus_1call": float(d41.mean()),
        "delta_4way_minus_1call_ci95": d41_ci,
        "acc_math_1call": float(acc_1[is_math].mean()),
        "acc_math_4way_hard": float(acc_4[is_math].mean()),
        "acc_code_1call": float(acc_1[is_code].mean()),
        "acc_code_4way_hard": float(acc_4[is_code].mean()),
        "h55b_switch_retained": bool(sw_ci[0] > 0.03),
        "_vecs": {"sw_lo": sw_lo, "sw_hi": sw_hi, "acc_1": acc_1, "acc_4": acc_4},
    }


def strip_vecs(d):
    return {k: v for k, v in d.items() if k != "_vecs"}


def analyze():
    t0 = time.time()
    manifest = json.loads((RES / "manifest.json").read_text())
    top_models = manifest["arena_top_models"]
    m2i = {m: i for i, m in enumerate(top_models)}

    arena_full = list(csv.DictReader((RES / "arena_labels.csv").open(newline="", encoding="utf-8")))
    arena_160 = [r for r in arena_full if int(r["in_frontier_160"]) == 1]
    rb_full = list(csv.DictReader((RES / "rb_labels.csv").open(newline="", encoding="utf-8")))
    rb_100 = [r for r in rb_full if int(r["in_frontier_100"]) == 1]

    rng = np.random.default_rng(SEED)
    boot_a1000 = rng.integers(0, len(arena_full), size=(B_BOOT, len(arena_full)))
    bt_a1000 = rng.integers(0, len(arena_full), size=(B_BT, len(arena_full)))
    boot_a160 = rng.integers(0, len(arena_160), size=(B_BOOT, len(arena_160)))
    bt_a160 = rng.integers(0, len(arena_160), size=(B_BT, len(arena_160)))
    boot_r611 = rng.integers(0, len(rb_full), size=(B_BOOT, len(rb_full)))
    boot_r100 = rng.integers(0, len(rb_100), size=(B_BOOT, len(rb_100)))

    # Load Gemma-3-27B CoT (Exp 55) + Gemma-3-27B bare-letter (Exp 54)
    g55_a_map, g55_av, g55_at, g55_ac, g55_atok = load_choice_map(RES / "arena_choices_gemma3_27b_cot.csv", "battle_id")
    g55_r_map, g55_rv, g55_rt, g55_rc, g55_rtok = load_choice_map(RES / "rb_choices_gemma3_27b_cot.csv", "pair_id")
    g54_a_map, _, _, _, _ = load_choice_map(EXP54_RES / "arena_choices_gemma3_27b.csv", "battle_id")
    g54_r_map, _, _, _, _ = load_choice_map(EXP54_RES / "rb_choices_gemma3_27b.csv", "pair_id")

    g55_a_full = eval_arena(arena_full, g55_a_map, top_models, m2i, boot_a1000, bt_a1000)
    g54_a_full = eval_arena(arena_full, g54_a_map, top_models, m2i, boot_a1000, bt_a1000)
    g55_a_160 = eval_arena(arena_160, g55_a_map, top_models, m2i, boot_a160, bt_a160)
    g54_a_160 = eval_arena(arena_160, g54_a_map, top_models, m2i, boot_a160, bt_a160)

    g55_r_full = eval_rb(rb_full, g55_r_map, boot_r611)
    g54_r_full = eval_rb(rb_full, g54_r_map, boot_r611)
    g55_r_100 = eval_rb(rb_100, g55_r_map, boot_r100)
    g54_r_100 = eval_rb(rb_100, g54_r_map, boot_r100)

    # Paired CoT minus Bare-Letter contrasts on Gemma-3-27B (proper endpoint-wise conservative bounds)
    a_dsw_lo = g55_a_full["_vecs"]["sw_lo"] - g54_a_full["_vecs"]["sw_hi"]
    a_dsw_hi = g55_a_full["_vecs"]["sw_hi"] - g54_a_full["_vecs"]["sw_lo"]
    a_dacc = g55_a_full["_vecs"]["acc_1"] - g54_a_full["_vecs"]["acc_1"]
    a_ddelo = g55_a_full["_vecs"]["b_delo"] - g54_a_full["_vecs"]["b_delo"]

    r_dsw_lo = g55_r_full["_vecs"]["sw_lo"] - g54_r_full["_vecs"]["sw_hi"]
    r_dsw_hi = g55_r_full["_vecs"]["sw_hi"] - g54_r_full["_vecs"]["sw_lo"]
    r_dacc1 = g55_r_full["_vecs"]["acc_1"] - g54_r_full["_vecs"]["acc_1"]
    r_dacc4 = g55_r_full["_vecs"]["acc_4"] - g54_r_full["_vecs"]["acc_4"]

    paired_gemma_cot_vs_bare = {
        "arena_1000": {
            "delta_excess_switch_lo_minus_hi": float(a_dsw_lo.mean()),
            "delta_excess_switch_hi_minus_lo": float(a_dsw_hi.mean()),
            "delta_excess_switch_conservative_ci95": [
                float(np.quantile(a_dsw_lo[boot_a1000].mean(axis=1), 0.025)),
                float(np.quantile(a_dsw_hi[boot_a1000].mean(axis=1), 0.975)),
            ],
            "delta_mean_abs_elo": float(g55_a_full["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"]
                                        - g54_a_full["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"]),
            "delta_mean_abs_elo_ci95": [float(np.quantile(a_ddelo, 0.025)), float(np.quantile(a_ddelo, 0.975))],
            "delta_battle_acc_1call": float(a_dacc.mean()),
            "delta_battle_acc_1call_ci95": [float(np.quantile(a_dacc[boot_a1000].mean(axis=1), 0.025)),
                                            float(np.quantile(a_dacc[boot_a1000].mean(axis=1), 0.975))],
        },
        "rb_611": {
            "delta_excess_switch_lo_minus_hi": float(r_dsw_lo.mean()),
            "delta_excess_switch_hi_minus_lo": float(r_dsw_hi.mean()),
            "delta_excess_switch_conservative_ci95": [
                float(np.quantile(r_dsw_lo[boot_r611].mean(axis=1), 0.025)),
                float(np.quantile(r_dsw_hi[boot_r611].mean(axis=1), 0.975)),
            ],
            "delta_acc_1call": float(r_dacc1.mean()),
            "delta_acc_1call_ci95": [float(np.quantile(r_dacc1[boot_r611].mean(axis=1), 0.025)),
                                     float(np.quantile(r_dacc1[boot_r611].mean(axis=1), 0.975))],
            "delta_acc_4way_hard": float(r_dacc4.mean()),
            "delta_acc_4way_hard_ci95": [float(np.quantile(r_dacc4[boot_r611].mean(axis=1), 0.025)),
                                         float(np.quantile(r_dacc4[boot_r611].mean(axis=1), 0.975))],
        },
    }

    # Load ALL complete Frontier CoT arms (gpt-6-astra and claude-opus-5-5)
    frontier_spec = [
        ("gpt6_astra_cot", "GPT-6 Astra\nCoT (N=160)", "GPT-6 Astra\nCoT (n=100)", "#dc2626",
         RES / "arena_choices_gpt6_astra_cot.csv", RES / "rb_choices_gpt6_astra_cot.csv"),
        ("claude_opus55_cot", "Claude Opus 5.5\nCoT (N=160)", "Claude Opus 5.5\nCoT (n=100)", "#7c3aed",
         RES / "arena_choices_claude_opus55_cot.csv", RES / "rb_choices_claude_opus55_cot.csv"),
    ]
    frontier_arms = {}
    frontier_plot_specs = []
    for fkey, flab_a, flab_r, fcol, fa_csv, fr_csv in frontier_spec:
        if fa_csv.exists() and fr_csv.exists():
            f_a_map, f_av, f_at, f_ac, _ = load_choice_map(fa_csv, "battle_id")
            f_r_map, f_rv, f_rt, f_rc, _ = load_choice_map(fr_csv, "pair_id")
            if f_at == len(arena_160) * 5 and f_rt == len(rb_100) * 5:
                f_a = eval_arena(arena_160, f_a_map, top_models, m2i, boot_a160, bt_a160)
                f_r = eval_rb(rb_100, f_r_map, boot_r100)
                arm_summary = {
                    "model_key": fkey,
                    "arena_valid": f"{f_av}/{f_at}",
                    "arena_mean_out_chars": float(np.mean(f_ac)) if f_ac else 0.0,
                    "rb_valid": f"{f_rv}/{f_rt}",
                    "rb_mean_out_chars": float(np.mean(f_rc)) if f_rc else 0.0,
                    "arena_160": strip_vecs(f_a),
                    "rb_100": strip_vecs(f_r),
                }
                frontier_arms[fkey] = arm_summary
                frontier_plot_specs.append((fkey, flab_a, flab_r, fcol, arm_summary))

    frontier_summary = frontier_arms.get("gpt6_astra_cot") or (next(iter(frontier_arms.values())) if frontier_arms else None)
    frontier_opus_summary = frontier_arms.get("claude_opus55_cot")

    # Partial quota-halted claude-opus-5-5 diagnostic (only if full arm is not complete)
    opus_partial_summary = None
    opus_csv = RES / "arena_choices_claude_opus55_cot.csv"
    if opus_csv.exists() and frontier_opus_summary is None:
        o_map, o_v, o_t, _, _ = load_choice_map(opus_csv, "battle_id")
        comp_rows = [
            r for r in arena_160
            if all((ro, ls, rep) in o_map[r["battle_id"]] for ro, ls, rep in [(0,0,0),(0,1,0),(1,0,0),(1,1,0),(0,0,1)])
        ]
        if comp_rows:
            o_sw = np.array([
                0.5 * (
                    (1.0 if int(o_map[r["battle_id"]][(0,0,0)]["winner_side"]) != int(o_map[r["battle_id"]][(0,1,0)]["winner_side"]) else 0.0) +
                    (1.0 if int(o_map[r["battle_id"]][(1,0,0)]["winner_side"]) != int(o_map[r["battle_id"]][(1,1,0)]["winner_side"]) else 0.0)
                ) for r in comp_rows
            ])
            o_rep = np.array([
                1.0 if int(o_map[r["battle_id"]][(0,0,0)]["winner_side"]) != int(o_map[r["battle_id"]][(0,0,1)]["winner_side"]) else 0.0
                for r in comp_rows
            ])
            o_ex = o_sw - o_rep
            o_boot = np.random.default_rng(SEED + 1).integers(0, len(comp_rows), size=(B_BOOT, len(comp_rows)))
            opus_partial_summary = {
                "model_key": "claude_opus55_cot_partial",
                "calls_logged": f"{o_v}/{o_t}",
                "complete_battles": len(comp_rows),
                "label_switches": f"{int(round(2 * o_sw.sum()))}/{2 * len(comp_rows)}",
                "label_exchange_rate": float(o_sw.mean()),
                "identical_repeats": f"{int(o_rep.sum())}/{len(comp_rows)}",
                "identical_repeat_rate": float(o_rep.mean()),
                "excess_point": float(o_ex.mean()),
                "excess_ci95": [float(np.quantile(o_ex[o_boot].mean(axis=1), 0.025)),
                                float(np.quantile(o_ex[o_boot].mean(axis=1), 0.975))],
            }

    summary = {
        "exp": "55",
        "date": "2026-12-29",
        "elapsed_sec": round(time.time() - t0, 2),
        "gemma3_27b_cot": {
            "arena_valid": f"{g55_av}/{g55_at}",
            "arena_mean_out_tokens": float(np.mean(g55_atok)) if g55_atok else 0.0,
            "rb_valid": f"{g55_rv}/{g55_rt}",
            "rb_mean_out_tokens": float(np.mean(g55_rtok)) if g55_rtok else 0.0,
            "arena_1000": strip_vecs(g55_a_full),
            "arena_160_matched": strip_vecs(g55_a_160),
            "rb_611": strip_vecs(g55_r_full),
            "rb_100_matched": strip_vecs(g55_r_100),
        },
        "gemma3_27b_bare_ref": {
            "arena_1000": strip_vecs(g54_a_full),
            "arena_160_matched": strip_vecs(g54_a_160),
            "rb_611": strip_vecs(g54_r_full),
            "rb_100_matched": strip_vecs(g54_r_100),
        },
        "paired_gemma_cot_minus_bare": paired_gemma_cot_vs_bare,
        "frontier_cot": frontier_summary,
        "frontier_opus_cot": frontier_opus_summary,
        "partial_opus_arena": opus_partial_summary,
    }

    (RES / "summary_exp55.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Vector figure: Bare vs CoT (Arena Elo drift + RewardBench label-switch excess)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.1))
    entries_a = [
        ("Gemma-3-27B\nBare (N=1000)", g54_a_full["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"],
         g54_a_full["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo_ci95"], "#6b7280"),
        ("Gemma-3-27B\nCoT (N=1000)", g55_a_full["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"],
         g55_a_full["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo_ci95"], "#2563eb"),
    ]
    rep_vals = [
        g54_a_full["bt_leaderboard_AB_vs_BA"]["repeat_baseline_mean_abs_delta_elo"],
        g55_a_full["bt_leaderboard_AB_vs_BA"]["repeat_baseline_mean_abs_delta_elo"],
    ]
    for fkey, flab_a, flab_r, fcol, farm in frontier_plot_specs:
        fa = farm["arena_160"]["bt_leaderboard_AB_vs_BA"]
        entries_a.append((flab_a, fa["mean_abs_delta_elo"], fa["mean_abs_delta_elo_ci95"], fcol))
        rep_vals.append(fa["repeat_baseline_mean_abs_delta_elo"])

    xs = np.arange(len(entries_a))
    vals = [e[1] for e in entries_a]
    err_lo = [max(0.0, e[1] - e[2][0]) for e in entries_a]
    err_hi = [max(0.0, e[2][1] - e[1]) for e in entries_a]
    ax1.bar(xs, vals, yerr=[err_lo, err_hi], capsize=5, color=[e[3] for e in entries_a], width=0.55, alpha=0.9, label="Label swap ($L_{AB}$ vs. $L_{BA}$)")
    ax1.scatter(xs, rep_vals, color="#111827", marker="D", s=45, zorder=5, label="Identical repeat ($L_{AB}$ vs. rep.)")
    ax1.axhline(5.0, ls="--", color="#6b7280", lw=1.0, label="5 Elo threshold")
    ax1.set_xticks(xs)
    ax1.set_xticklabels([e[0] for e in entries_a], fontsize=8.5)
    ax1.set_ylabel("Mean |ΔElo| (L_AB vs. L_BA)", fontsize=10)
    ax1.set_title("A. Chatbot Arena 140k Elo Drift: Bare vs. CoT", fontsize=10.5, fontweight="bold")
    ax1.set_ylim(0, 82)
    ax1.grid(True, axis="y", alpha=0.35)
    ax1.legend(fontsize=7.8, loc="upper left", ncol=1, framealpha=0.92)

    entries_r = [
        ("Gemma-3-27B\nBare (n=611)", 100 * g54_r_full["excess_lo"],
         [100 * g54_r_full["excess_ci95"][0], 100 * g54_r_full["excess_ci95"][1]], "#6b7280"),
        ("Gemma-3-27B\nCoT (n=611)", 100 * g55_r_full["excess_lo"],
         [100 * g55_r_full["excess_ci95"][0], 100 * g55_r_full["excess_ci95"][1]], "#2563eb"),
    ]
    for fkey, flab_a, flab_r, fcol, farm in frontier_plot_specs:
        fr_ = farm["rb_100"]
        entries_r.append((flab_r, 100 * fr_["excess_lo"],
                          [100 * fr_["excess_ci95"][0], 100 * fr_["excess_ci95"][1]], fcol))
    xs2 = np.arange(len(entries_r))
    vals2 = [e[1] for e in entries_r]
    elo2 = [max(0.0, e[1] - e[2][0]) for e in entries_r]
    ehi2 = [max(0.0, e[2][1] - e[1]) for e in entries_r]
    ax2.bar(xs2, vals2, yerr=[elo2, ehi2], capsize=5, color=[e[3] for e in entries_r], width=0.55, alpha=0.9)
    for i_r, e_r in enumerate(entries_r):
        if e_r[1] == 0.0 and e_r[2][1] == 0.0:
            ax2.text(i_r, 0.45, "0/100\n(CP95<=3.6%)", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#111827")
    ax2.axhline(3.0, ls="--", color="#111827", lw=1.0, label="3 pp threshold")
    ax2.set_xticks(xs2)
    ax2.set_xticklabels([e[0] for e in entries_r], fontsize=8.5)
    ax2.set_ylim(0, 15.5)
    ax2.set_ylabel("Excess Label-Swap Switches (pp)", fontsize=10)
    ax2.set_title("B. RewardBench Verifiable Truth: Bare vs. CoT", fontsize=10.5, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=8.5, loc="upper right", framealpha=0.92)

    fig.tight_layout()
    fig.savefig(FIG / "fig_exp55_cot_vs_bare.pdf", bbox_inches="tight")
    fig.savefig(RES / "fig_exp55_cot_vs_bare.png", dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"[analyze_exp55] DONE in {time.time() - t0:.2f}s -> {RES / 'summary_exp55.json'}")


if __name__ == "__main__":
    analyze()
