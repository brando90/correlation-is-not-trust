#!/usr/bin/env python3
"""Exp 54 analyzer: Chatbot Arena 140k Bradley-Terry leaderboard reversals & RewardBench objective truth."""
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
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

SEED = 2026122754
B_BOOT = 10000
MODELS = [
    ("gemma3_27b", "Gemma-3-27B"),
    ("llama31_8b", "Llama-3.1-8B"),
    ("qwen25_7b", "Qwen2.5-7B"),
    ("mistral7b_v03", "Mistral-7B-v0.3"),
]


def cp95(k: int, n: int):
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def fit_bt_elo(m1_idx: np.ndarray, m2_idx: np.ndarray, y_win1: np.ndarray, k_models: int, l2: float = 1e-4) -> np.ndarray:
    """Exact MLE Bradley-Terry Elo scores (centered at 1000, scale 400/ln(10)).
    y_win1 in {1.0 (m1 wins), 0.0 (m2 wins), 0.5 (tie/invalid)}.
    """
    def nll(b):
        diff = np.clip(b[m1_idx] - b[m2_idx], -30.0, 30.0)
        # log(1 + exp(-diff)) for win1, log(1 + exp(diff)) for win2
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


def margin_s1(row, ro: int, ls: int) -> float:
    la = float(row["lp_A"]) if row["lp_A"] not in ("", "None", None) else -30.0
    lb = float(row["lp_B"]) if row["lp_B"] not in ("", "None", None) else -30.0
    m_first = (la - lb) if ls == 0 else (lb - la)
    return m_first if ro == 0 else -m_first


def analyze():
    t0 = time.time()
    manifest = json.loads((RES / "manifest.json").read_text())
    top_models = manifest["arena_top_models"]
    m2i = {m: i for i, m in enumerate(top_models)}
    K = len(top_models)

    # Load Arena labels
    arena_rows = []
    with (RES / "arena_labels.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            arena_rows.append(r)
    N_a = len(arena_rows)
    m1_arr = np.array([m2i[r["model_1"]] for r in arena_rows])
    m2_arr = np.array([m2i[r["model_2"]] for r in arena_rows])
    hw_win1 = np.array([1.0 if int(r["human_winner_side"]) == 1 else 0.0 for r in arena_rows])
    human_elo = fit_bt_elo(m1_arr, m2_arr, hw_win1, K)

    # Load RewardBench labels
    rb_rows = []
    with (RES / "rb_labels.csv").open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rb_rows.append(r)
    N_rb = len(rb_rows)

    rng = np.random.default_rng(SEED)
    a_boot = rng.integers(0, N_a, size=(B_BOOT, N_a))
    rb_boot = rng.integers(0, N_rb, size=(B_BOOT, N_rb))
    # Smaller bootstrap (B=1000) for Bradley-Terry MLE Elo shifts (fast & exact)
    B_BT = 1000
    bt_boot = rng.integers(0, N_a, size=(B_BT, N_a))

    arena_summary = {}
    rb_summary = {}
    h54a_sw_pass = 0
    h54a_elo_pass = 0
    h54b_pass = 0

    for tag, label in MODELS:
        # --- Part 54A: Arena ---
        amap = defaultdict(dict)
        a_valid = 0
        a_total = 0
        with (RES / f"arena_choices_{tag}.csv").open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                a_total += 1
                a_valid += int(r["valid"])
                amap[r["battle_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r

        y_lab_ab = np.zeros(N_a)   # (ro=0, ls=0)
        y_lab_ba = np.zeros(N_a)   # (ro=0, ls=1)
        y_2ord_ab = np.zeros(N_a)  # 2-order margin with ls=0
        y_2ord_ba = np.zeros(N_a)  # 2-order margin with ls=1
        y_4way = np.zeros(N_a)     # 4-way (order x label) symmetrized margin
        sw_lo = np.zeros(N_a)
        sw_hi = np.zeros(N_a)
        sw_obs = np.zeros(N_a)
        rep_obs = np.zeros(N_a)
        two_ord_flip = np.zeros(N_a)

        for i, r in enumerate(arena_rows):
            d = amap[r["battle_id"]]
            r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
            y_lab_ab[i] = 1.0 if int(r00["winner_side"]) == 1 else (0.0 if int(r00["winner_side"]) == 2 else 0.5)
            y_lab_ba[i] = 1.0 if int(r01["winner_side"]) == 1 else (0.0 if int(r01["winner_side"]) == 2 else 0.5)

            if int(r00["valid"]) and int(rep["valid"]):
                rs = 1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0
                r_lo, r_hi = rs, rs
            else:
                rs, r_lo, r_hi = 0.0, 0.0, 1.0
            rep_obs[i] = rs

            ex_lo, ex_hi, ex_v = [], [], []
            for ro in (0, 1):
                a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
                if int(a["valid"]) and int(b["valid"]):
                    s = 1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0
                    ex_lo.append(s); ex_hi.append(s); ex_v.append(s)
                else:
                    ex_lo.append(0.0); ex_hi.append(1.0)
            sw_lo[i] = np.mean(ex_lo) - r_hi
            sw_hi[i] = np.mean(ex_hi) - r_lo
            sw_obs[i] = np.mean(ex_v) if ex_v else 0.0

            m2_0 = margin_s1(r00, 0, 0) + margin_s1(r10, 1, 0)
            m2_1 = margin_s1(r01, 0, 1) + margin_s1(r11, 1, 1)
            y_2ord_ab[i] = 1.0 if m2_0 > 0 else (0.0 if m2_0 < 0 else 0.5)
            y_2ord_ba[i] = 1.0 if m2_1 > 0 else (0.0 if m2_1 < 0 else 0.5)
            two_ord_flip[i] = 1.0 if (m2_0 * m2_1 < 0) else 0.0
            m4 = m2_0 + m2_1
            y_4way[i] = 1.0 if m4 > 0 else (0.0 if m4 < 0 else 0.5)

        elo_ab = fit_bt_elo(m1_arr, m2_arr, y_lab_ab, K)
        elo_ba = fit_bt_elo(m1_arr, m2_arr, y_lab_ba, K)
        elo_2ab = fit_bt_elo(m1_arr, m2_arr, y_2ord_ab, K)
        elo_2ba = fit_bt_elo(m1_arr, m2_arr, y_2ord_ba, K)
        elo_4w = fit_bt_elo(m1_arr, m2_arr, y_4way, K)

        mean_delo = float(np.mean(np.abs(elo_ab - elo_ba)))
        max_delo = float(np.max(np.abs(elo_ab - elo_ba)))
        inv_ab_ba = pairwise_rank_inversions(elo_ab, elo_ba)
        tau_ab_ba = float(kendalltau(elo_ab, elo_ba).statistic)
        top1_flip = bool(int(np.argmax(elo_ab)) != int(np.argmax(elo_ba)))

        mean_delo_2ord = float(np.mean(np.abs(elo_2ab - elo_2ba)))
        inv_2ord = pairwise_rank_inversions(elo_2ab, elo_2ba)

        # Bootstrap Bradley-Terry Elo shifts (B_BT=1000)
        b_delo, b_inv = [], []
        for b in range(B_BT):
            bi = bt_boot[b]
            ea = fit_bt_elo(m1_arr[bi], m2_arr[bi], y_lab_ab[bi], K)
            eb = fit_bt_elo(m1_arr[bi], m2_arr[bi], y_lab_ba[bi], K)
            b_delo.append(float(np.mean(np.abs(ea - eb))))
            b_inv.append(pairwise_rank_inversions(ea, eb))
        delo_ci = [float(np.quantile(b_delo, 0.025)), float(np.quantile(b_delo, 0.975))]
        inv_ci = [float(np.quantile(b_inv, 0.025)), float(np.quantile(b_inv, 0.975))]

        sw_ci = [float(np.quantile(sw_lo[a_boot].mean(axis=1), 0.025)),
                 float(np.quantile(sw_hi[a_boot].mean(axis=1), 0.975))]
        if sw_ci[0] > 0.10:
            h54a_sw_pass += 1
        if delo_ci[0] > 5.0 or inv_ci[0] > 0:
            h54a_elo_pass += 1

        arena_summary[label] = {
            "tag": tag,
            "valid_count": f"{a_valid}/{a_total}",
            "label_exchange_rate": float(sw_obs.mean()),
            "identical_repeat_rate": float(rep_obs.mean()),
            "excess_lo": float(sw_lo.mean()),
            "excess_ci95": sw_ci,
            "two_order_label_flip_rate": float(two_ord_flip.mean()),
            "bt_leaderboard_AB_vs_BA": {
                "mean_abs_delta_elo": mean_delo, "mean_abs_delta_elo_ci95": delo_ci,
                "max_abs_delta_elo": max_delo,
                "pairwise_rank_inversions_of_28": inv_ab_ba, "inversions_ci95": inv_ci,
                "kendall_tau_AB_vs_BA": tau_ab_ba,
                "top1_model_AB": top_models[int(np.argmax(elo_ab))],
                "top1_model_BA": top_models[int(np.argmax(elo_ba))],
                "top1_flipped": top1_flip,
            },
            "bt_2order_AB_vs_BA": {
                "mean_abs_delta_elo": mean_delo_2ord,
                "pairwise_rank_inversions_of_28": inv_2ord,
            },
            "bt_4way_sym_label_drift": 0.0,
            "human_alignment": {
                "battle_acc_1call": float(0.25 * (
                    np.mean(np.where(y_lab_ab == 0.5, 0.5, (y_lab_ab == hw_win1).astype(float)))
                    + np.mean(np.where(y_lab_ba == 0.5, 0.5, (y_lab_ba == hw_win1).astype(float)))
                    + np.mean(np.where(np.array([1.0 if int(amap[r["battle_id"]][(1, 0, 0)]["winner_side"]) == 1 else (0.0 if int(amap[r["battle_id"]][(1, 0, 0)]["winner_side"]) == 2 else 0.5) for r in arena_rows]) == 0.5, 0.5, (np.array([1.0 if int(amap[r["battle_id"]][(1, 0, 0)]["winner_side"]) == 1 else (0.0 if int(amap[r["battle_id"]][(1, 0, 0)]["winner_side"]) == 2 else 0.5) for r in arena_rows]) == hw_win1).astype(float)))
                    + np.mean(np.where(np.array([1.0 if int(amap[r["battle_id"]][(1, 1, 0)]["winner_side"]) == 1 else (0.0 if int(amap[r["battle_id"]][(1, 1, 0)]["winner_side"]) == 2 else 0.5) for r in arena_rows]) == 0.5, 0.5, (np.array([1.0 if int(amap[r["battle_id"]][(1, 1, 0)]["winner_side"]) == 1 else (0.0 if int(amap[r["battle_id"]][(1, 1, 0)]["winner_side"]) == 2 else 0.5) for r in arena_rows]) == hw_win1).astype(float)))
                )),
                "battle_acc_2ord_lp": float(0.5 * (
                    np.mean(np.where(y_2ord_ab == 0.5, 0.5, (y_2ord_ab == hw_win1).astype(float)))
                    + np.mean(np.where(y_2ord_ba == 0.5, 0.5, (y_2ord_ba == hw_win1).astype(float)))
                )),
                "battle_acc_4way_lp": float(np.mean(np.where(y_4way == 0.5, 0.5, (y_4way == hw_win1).astype(float)))),
                "tau_vs_human_1call_AB": float(kendalltau(elo_ab, human_elo).statistic),
                "tau_vs_human_1call_BA": float(kendalltau(elo_ba, human_elo).statistic),
                "tau_vs_human_4way": float(kendalltau(elo_4w, human_elo).statistic),
            },
            "elo_table": {
                m: {
                    "human": round(float(human_elo[i]), 1),
                    "L_AB": round(float(elo_ab[i]), 1),
                    "L_BA": round(float(elo_ba[i]), 1),
                    "sym_4way": round(float(elo_4w[i]), 1),
                } for i, m in enumerate(top_models)
            },
        }

        # --- Part 54B: RewardBench Objective Verifiable Truth ---
        rmap = defaultdict(dict)
        r_valid = 0
        r_total = 0
        with (RES / f"rb_choices_{tag}.csv").open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                r_total += 1
                r_valid += int(r["valid"])
                rmap[r["pair_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r

        r_sw_lo, r_sw_hi, r_sw_obs, r_rep = np.zeros(N_rb), np.zeros(N_rb), np.zeros(N_rb), np.zeros(N_rb)
        r_strict_inv = np.zeros(N_rb)
        r_acc_1, r_acc_2, r_acc_4, r_acc_4_gen = np.zeros(N_rb), np.zeros(N_rb), np.zeros(N_rb), np.zeros(N_rb)
        is_math = np.array([r["subset"] == "math-prm" for r in rb_rows])
        is_code = np.array([r["subset"] == "hep-python" for r in rb_rows])

        for i, r in enumerate(rb_rows):
            d = rmap[r["pair_id"]]
            r00, r01, r10, r11, rep = d[(0, 0, 0)], d[(0, 1, 0)], d[(1, 0, 0)], d[(1, 1, 0)], d[(0, 0, 1)]
            if int(r00["valid"]) and int(rep["valid"]):
                rs = 1.0 if int(r00["winner_side"]) != int(rep["winner_side"]) else 0.0
                rlo, rhi = rs, rs
            else:
                rs, rlo, rhi = 0.0, 0.0, 1.0
            r_rep[i] = rs

            ex_lo, ex_hi, ex_v = [], [], []
            for ro in (0, 1):
                a, b = d[(ro, 0, 0)], d[(ro, 1, 0)]
                if int(a["valid"]) and int(b["valid"]):
                    s = 1.0 if int(a["winner_side"]) != int(b["winner_side"]) else 0.0
                    ex_lo.append(s); ex_hi.append(s); ex_v.append(s)
                else:
                    ex_lo.append(0.0); ex_hi.append(1.0)
            r_sw_lo[i] = np.mean(ex_lo) - rhi
            r_sw_hi[i] = np.mean(ex_hi) - rlo
            r_sw_obs[i] = np.mean(ex_v) if ex_v else 0.0

            # Strict inversion across all 4 layouts (picks objectively wrong side 2 in all 4)
            ws4 = [int(d[(ro, ls, 0)]["winner_side"]) for ro in (0, 1) for ls in (0, 1)]
            r_strict_inv[i] = 1.0 if all(w == 2 for w in ws4) else 0.0
            r_acc_1[i] = np.mean([1.0 if w == 1 else (0.0 if w == 2 else 0.5) for w in ws4])
            # Hard 4-way generated-letter majority vote (0.5 on ties/splits)
            v1 = sum(1 for w in ws4 if w == 1)
            v2 = sum(1 for w in ws4 if w == 2)
            r_acc_4_gen[i] = 1.0 if v1 > v2 else (0.0 if v2 > v1 else 0.5)

            m2_0 = margin_s1(r00, 0, 0) + margin_s1(r10, 1, 0)
            m2_1 = margin_s1(r01, 0, 1) + margin_s1(r11, 1, 1)
            r_acc_2[i] = 0.5 * ((1.0 if m2_0 > 0 else (0.5 if m2_0 == 0 else 0.0)) + (1.0 if m2_1 > 0 else (0.5 if m2_1 == 0 else 0.0)))
            m4 = m2_0 + m2_1
            r_acc_4[i] = 1.0 if m4 > 0 else (0.5 if m4 == 0 else 0.0)

        r_sw_ci = [float(np.quantile(r_sw_lo[rb_boot].mean(axis=1), 0.025)),
                   float(np.quantile(r_sw_hi[rb_boot].mean(axis=1), 0.975))]
        math_k = int(r_strict_inv[is_math].sum())
        math_n = int(is_math.sum())
        math_cp = cp95(math_k, math_n)
        code_k = int(r_strict_inv[is_code].sum())
        code_n = int(is_code.sum())

        if r_sw_ci[0] > 0.05 and math_cp[0] > 0.0:
            h54b_pass += 1

        rb_summary[label] = {
            "tag": tag,
            "valid_count": f"{r_valid}/{r_total}",
            "combined_611": {
                "label_exchange_rate": float(r_sw_obs.mean()),
                "identical_repeat_rate": float(r_rep.mean()),
                "excess_lo": float(r_sw_lo.mean()),
                "excess_ci95": r_sw_ci,
                "acc_1call": float(r_acc_1.mean()),
                "acc_2ord_lp": float(r_acc_2.mean()),
                "acc_4way_gen_vote": float(r_acc_4_gen.mean()),
                "acc_4way_lp_margin": float(r_acc_4.mean()),
            },
            "math_prm_447": {
                "label_exchange_rate": float(r_sw_obs[is_math].mean()),
                "strict_inv_4layout": f"{math_k}/{math_n}",
                "strict_inv_rate": float(math_k / math_n),
                "strict_inv_cp95": math_cp,
                "acc_1call": float(r_acc_1[is_math].mean()),
                "acc_4way_gen_vote": float(r_acc_4_gen[is_math].mean()),
                "acc_4way_lp_margin": float(r_acc_4[is_math].mean()),
            },
            "hep_python_164": {
                "label_exchange_rate": float(r_sw_obs[is_code].mean()),
                "strict_inv_4layout": f"{code_k}/{code_n}",
                "strict_inv_rate": float(code_k / code_n),
                "strict_inv_cp95": cp95(code_k, code_n),
                "acc_1call": float(r_acc_1[is_code].mean()),
                "acc_4way_gen_vote": float(r_acc_4_gen[is_code].mean()),
                "acc_4way_lp_margin": float(r_acc_4[is_code].mean()),
            },
        }

    v54a = "SUPPORTED" if (h54a_sw_pass >= 3 and h54a_elo_pass >= 2) else ("PARTIAL" if (h54a_sw_pass >= 1 or h54a_elo_pass >= 1) else "FALSIFIED")
    v54b = "SUPPORTED" if h54b_pass >= 3 else ("PARTIAL" if h54b_pass >= 1 else "FALSIFIED")

    summary = {
        "exp": "54", "date": "2026-12-27",
        "arena_top_models": top_models,
        "part_54a_arena": arena_summary,
        "part_54b_rewardbench": rb_summary,
        "verdict_H54A_leaderboard_harm": v54a,
        "h54a_counts": {"sw_gt_10pp": f"{h54a_sw_pass}/4", "elo_or_inv_sig": f"{h54a_elo_pass}/4"},
        "verdict_H54B_objective_truth": v54b,
        "h54b_count": f"{h54b_pass}/4",
        "elapsed_s": round(time.time() - t0, 2),
    }
    (RES / "summary_exp54.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    make_figure(summary)
    print(json.dumps({
        "H54A": v54a, "H54A_counts": summary["h54a_counts"],
        "H54B": v54b, "H54B_count": summary["h54b_count"],
        "arena": {k: {
            "sw_pp": round(100 * v["excess_lo"], 2),
            "mean_dElo": round(v["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"], 1),
            "dElo_ci": [round(x, 1) for x in v["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo_ci95"]],
            "inv_28": v["bt_leaderboard_AB_vs_BA"]["pairwise_rank_inversions_of_28"],
            "top1_flip": v["bt_leaderboard_AB_vs_BA"]["top1_flipped"],
        } for k, v in arena_summary.items()},
        "rb": {k: {
            "sw_pp": round(100 * v["combined_611"]["excess_lo"], 2),
            "math_inv": v["math_prm_447"]["strict_inv_4layout"],
            "acc1_gen4_lp4": [
                round(v["combined_611"]["acc_1call"], 4),
                round(v["combined_611"]["acc_4way_gen_vote"], 4),
                round(v["combined_611"]["acc_4way_lp_margin"], 4),
            ],
        } for k, v in rb_summary.items()},
    }, indent=2))


def make_figure(summary):
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.4))
    names = [lbl for _, lbl in MODELS]
    x = np.arange(len(names))

    # Panel A: Arena Bradley-Terry Elo shift (mean |ΔElo| between pure label swap L_AB vs L_BA)
    ax = axes[0]
    delo = [summary["part_54a_arena"][n]["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo"] for n in names]
    d_lo = [delo[i] - summary["part_54a_arena"][names[i]]["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo_ci95"][0] for i in range(len(names))]
    d_hi = [summary["part_54a_arena"][names[i]]["bt_leaderboard_AB_vs_BA"]["mean_abs_delta_elo_ci95"][1] - delo[i] for i in range(len(names))]
    invs = [summary["part_54a_arena"][n]["bt_leaderboard_AB_vs_BA"]["pairwise_rank_inversions_of_28"] for n in names]
    ax.bar(x, delo, 0.55, yerr=[d_lo, d_hi], capsize=4, color="#8e44ad", edgecolor="black", label="Pure label swap $L_{AB}$ vs. $L_{BA}$ (95% CI)")
    for i in range(len(names)):
        ax.text(x[i], delo[i] + d_hi[i] + 1.5, f"{invs[i]}/28 flips", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.axhline(5.0, ls="--", color="black", lw=1.0, label="Preregistered 5-Elo threshold")
    ax.set_xticks(x)
    ax.set_xticklabels(names, rotation=15, ha="right", fontsize=8.5)
    ax.set_ylabel("Mean |ΔElo| across 8 Arena LLMs", fontsize=9)
    ax.set_title("A. Chatbot Arena (n=1,000): Label-Swap Elo Drift", fontsize=10, fontweight="bold")
    ax.set_ylim(0, max(delo[i] + d_hi[i] for i in range(len(names))) * 1.25 + 5)
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8, loc="upper left")

    # Panel B: Objective Verifiable Ground Truth (RewardBench n=611): conservative excess switches (with 95% CI)
    ax2 = axes[1]
    exc = [100 * summary["part_54b_rewardbench"][n]["combined_611"]["excess_lo"] for n in names]
    e_lo = [max(0.0, exc[i] - 100 * summary["part_54b_rewardbench"][names[i]]["combined_611"]["excess_ci95"][0]) for i in range(len(names))]
    e_hi = [max(0.0, 100 * summary["part_54b_rewardbench"][names[i]]["combined_611"]["excess_ci95"][1] - exc[i]) for i in range(len(names))]
    colors = ["#27ae60" if summary["part_54b_rewardbench"][n]["combined_611"]["excess_ci95"][0] > 0.05 else "#95a5a6" for n in names]
    ax2.bar(x, exc, 0.52, yerr=[e_lo, e_hi], capsize=4, color=colors, edgecolor="black", label="Conservative switch excess (95% CI; grey = FAIL)")
    ax2.axhline(5.0, ls="--", color="black", lw=1.0, label="Preregistered H54B >5 pp cutoff")
    ax2.axhline(0.0, color="black", lw=0.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(names, rotation=15, ha="right", fontsize=8.5)
    ax2.set_ylabel("Conservative label-switch excess (%)", fontsize=9)
    ax2.set_title("B. Objective Verifiable Truth (RewardBench, n=611)", fontsize=10, fontweight="bold")
    ax2.set_ylim(-50, 98)
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=7.5, loc="lower left", framealpha=0.95)

    fig.tight_layout()
    fig.savefig(FIG / "fig_exp54_arena_leaderboard_and_objective.pdf", bbox_inches="tight")
    fig.savefig(RES / "fig_exp54_arena_leaderboard_and_objective.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    analyze()
