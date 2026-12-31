#!/usr/bin/env python3
"""Exp 58 analyzer: larger-n preference-arm native-think excess follow-up."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import beta as beta_dist

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
EXP57 = (
    REPO
    / "experiments/57_within_rewardbench_verifiability_split_start_30Dec2026"
    / "results"
)

SEED = 2026123058
B_BOOT = 10000
BONF_M = 2
BONF_Q = (0.025 / BONF_M, 1.0 - 0.025 / BONF_M)
LAYOUTS = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1)]


def cp95(k: int, n: int):
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def hard_vote_win1(rows_list) -> float:
    v1 = sum(1 for r in rows_list if int(r["winner_side"]) == 1)
    v2 = sum(1 for r in rows_list if int(r["winner_side"]) == 2)
    return 1.0 if v1 > v2 else (0.0 if v2 > v1 else 0.5)


def load_choice_map(csv_path: Path):
    mp = defaultdict(dict)
    valid = 0
    total = 0
    trunc_think = 0
    out_toks = []
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            total += 1
            valid += int(r["valid"])
            if r.get("letter") == "TRUNC_THINK":
                trunc_think += 1
            if r.get("out_tokens", "") != "":
                out_toks.append(int(r["out_tokens"]))
            mp[r["pair_id"]][(int(r["resp_order"]), int(r["label_swap"]), int(r["is_repeat"]))] = r
    return mp, {
        "valid": valid,
        "total": total,
        "valid_str": f"{valid}/{total}",
        "trunc_think": trunc_think,
        "mean_out_tokens": float(np.mean(out_toks)) if out_toks else 0.0,
    }


def complete_pair_ids(rows, maps):
    keep = []
    for r in rows:
        pid = r["pair_id"]
        ok = True
        for mp in maps:
            d = mp.get(pid, {})
            if any(layout not in d for layout in LAYOUTS):
                ok = False
                break
        if ok:
            keep.append(r)
    return keep


def eval_arm(rows, rmap, boot):
    N = len(rows)
    sw_lo, sw_hi, sw_obs, rep_obs = [np.zeros(N) for _ in range(4)]
    acc_1, acc_1_lo, acc_1_hi, acc_4 = [np.zeros(N) for _ in range(4)]
    strict_inv = np.zeros(N)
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
                ex_lo.append(s)
                ex_hi.append(s)
                ex_v.append(s)
            else:
                ex_lo.append(0.0)
                ex_hi.append(1.0)
        sw_lo[i] = np.mean(ex_lo) - rhi
        sw_hi[i] = np.mean(ex_hi) - rlo
        sw_obs[i] = np.mean(ex_v) if ex_v else 0.0

        ws4 = [int(d[(ro, ls, 0)]["winner_side"]) for ro in (0, 1) for ls in (0, 1)]
        strict_inv[i] = 1.0 if all(w == 2 for w in ws4) else 0.0
        acc_1[i] = np.mean([1.0 if w == 1 else (0.0 if w == 2 else 0.5) for w in ws4])
        acc_1_lo[i] = np.mean([1.0 if w == 1 else 0.0 for w in ws4])
        acc_1_hi[i] = np.mean([0.0 if w == 2 else 1.0 for w in ws4])
        acc_4[i] = hard_vote_win1([r00, r01, r10, r11])

    sw_ci = [
        float(np.quantile(sw_lo[boot].mean(axis=1), 0.025)),
        float(np.quantile(sw_hi[boot].mean(axis=1), 0.975)),
    ]
    sw_bonf = [
        float(np.quantile(sw_lo[boot].mean(axis=1), BONF_Q[0])),
        float(np.quantile(sw_hi[boot].mean(axis=1), BONF_Q[1])),
    ]
    acc_ci = [
        float(np.quantile(acc_1[boot].mean(axis=1), 0.025)),
        float(np.quantile(acc_1[boot].mean(axis=1), 0.975)),
    ]
    return {
        "n_pairs": N,
        "valid_calls": f"{valid_calls}/{5 * N}",
        "trunc_think_calls": trunc_calls,
        "trunc_rate": trunc_calls / (5 * N) if N else 0.0,
        "label_exchange_rate": float(sw_obs.mean()) if N else 0.0,
        "identical_repeat_rate": float(rep_obs.mean()) if N else 0.0,
        "excess_lo": float(sw_lo.mean()) if N else 0.0,
        "excess_hi": float(sw_hi.mean()) if N else 0.0,
        "excess_ci95": sw_ci,
        "excess_bonf_m2_ci95": sw_bonf,
        "acc_1call": float(acc_1.mean()) if N else 0.0,
        "acc_1call_ci95": acc_ci,
        "acc_1call_id_bounds": [float(acc_1_lo.mean()) if N else 0.0, float(acc_1_hi.mean()) if N else 0.0],
        "acc_4way_hard": float(acc_4.mean()) if N else 0.0,
        "strict_inv": f"{int(strict_inv.sum())}/{N}",
        "strict_inv_cp95": cp95(int(strict_inv.sum()), N) if N else [0.0, 1.0],
        "_vecs": {
            "sw_lo": sw_lo, "sw_hi": sw_hi, "acc_1": acc_1,
            "acc_1_lo": acc_1_lo, "acc_1_hi": acc_1_hi, "acc_4": acc_4,
        },
    }


def paired_regime(block_think, block_bare, boot):
    va, vb = block_think["_vecs"], block_bare["_vecs"]
    dacc = va["acc_1"] - vb["acc_1"]
    dacc_lo = va["acc_1_lo"] - vb["acc_1_hi"]
    dacc_hi = va["acc_1_hi"] - vb["acc_1_lo"]
    dsw_lo = va["sw_lo"] - vb["sw_hi"]
    dsw_hi = va["sw_hi"] - vb["sw_lo"]
    return {
        "delta_acc_1call": float(dacc.mean()),
        "delta_acc_1call_ci95": [
            float(np.quantile(dacc[boot].mean(axis=1), 0.025)),
            float(np.quantile(dacc[boot].mean(axis=1), 0.975)),
        ],
        "delta_acc_1call_bonf_m2_ci95": [
            float(np.quantile(dacc[boot].mean(axis=1), BONF_Q[0])),
            float(np.quantile(dacc[boot].mean(axis=1), BONF_Q[1])),
        ],
        "delta_acc_1call_id_bounds": [float(dacc_lo.mean()), float(dacc_hi.mean())],
        "delta_excess_ci95": [
            float(np.quantile(dsw_lo[boot].mean(axis=1), 0.025)),
            float(np.quantile(dsw_hi[boot].mean(axis=1), 0.975)),
        ],
        "delta_excess_bonf_m2_ci95": [
            float(np.quantile(dsw_lo[boot].mean(axis=1), BONF_Q[0])),
            float(np.quantile(dsw_hi[boot].mean(axis=1), BONF_Q[1])),
        ],
        "delta_excess_lo": float(dsw_lo.mean()),
    }


def strip_vecs(block):
    out = dict(block)
    out.pop("_vecs", None)
    return out


def score_primary(native_block, n_complete, trunc_fail):
    bonf = native_block["excess_bonf_m2_ci95"]
    h58a = "RETAINED" if bonf[0] > 0.03 else "ELIMINATED_OR_NOT_ESTABLISHED"
    h58b = "SUPPORTED" if bonf[0] > 0.0 else "ELIMINATED_OR_NOT_ESTABLISHED"
    if n_complete < 160:
        h58a = "NOT_ESTABLISHED"
        h58b = "NOT_ESTABLISHED"
    if trunc_fail:
        if h58a != "RETAINED":
            h58a = "ELIMINATED_OR_NOT_ESTABLISHED"
        if h58b != "SUPPORTED":
            h58b = "ELIMINATED_OR_NOT_ESTABLISHED"
    joint = "SUPPORTED" if (h58a == "RETAINED" and h58b == "SUPPORTED") else "NOT_SUPPORTED"
    return h58a, h58b, joint


def analyze_cohort(rows, maps, metas, seed):
    rng = np.random.default_rng(seed)
    boot = rng.integers(0, len(rows), size=(B_BOOT, len(rows)))
    arms = {}
    for reg in ("bare_nothink", "native_think"):
        block = eval_arm(rows, maps[reg], boot)
        block.update(metas[reg])
        arms[reg] = block
    contrast = paired_regime(arms["native_think"], arms["bare_nothink"], boot)
    return arms, contrast


def main():
    labels = list(csv.DictReader((RES / "preference_labels_200.csv").open(newline="", encoding="utf-8")))
    maps, metas = {}, {}
    for reg in ("bare_nothink", "native_think"):
        maps[reg], metas[reg] = load_choice_map(RES / f"preference_qwen3_14b_{reg}.csv")
    complete = complete_pair_ids(labels, [maps["bare_nothink"], maps["native_think"]])
    n_complete = len(complete)
    analysis_rows = complete if n_complete < 200 else labels
    arms, contrast = analyze_cohort(analysis_rows, maps, metas, SEED)
    trunc_fail = arms["native_think"]["trunc_rate"] > 0.20
    h58a, h58b, joint = score_primary(arms["native_think"], n_complete, trunc_fail)

    pooled = None
    exp57_labels_path = EXP57 / "preference_labels_100.csv"
    exp57_bare = EXP57 / "preference_qwen3_14b_bare_nothink.csv"
    exp57_native = EXP57 / "preference_qwen3_14b_native_think.csv"
    if exp57_labels_path.exists() and exp57_bare.exists() and exp57_native.exists() and n_complete == 200:
        exp57_rows = list(csv.DictReader(exp57_labels_path.open(newline="", encoding="utf-8")))
        pmaps, pmetas = {}, {}
        pmaps["bare_nothink"], m_b = load_choice_map(exp57_bare)
        pmaps["native_think"], m_n = load_choice_map(exp57_native)
        for reg, src_map, src_meta in (
            ("bare_nothink", maps["bare_nothink"], metas["bare_nothink"]),
            ("native_think", maps["native_think"], metas["native_think"]),
        ):
            merged = dict(pmaps[reg])
            merged.update(src_map)
            pmaps[reg] = merged
            pmetas[reg] = {
                "valid": src_meta["valid"] + (m_b if reg == "bare_nothink" else m_n)["valid"],
                "total": src_meta["total"] + (m_b if reg == "bare_nothink" else m_n)["total"],
            }
            pmetas[reg]["valid_str"] = f"{pmetas[reg]['valid']}/{pmetas[reg]['total']}"
            pmetas[reg]["trunc_think"] = src_meta["trunc_think"] + (m_b if reg == "bare_nothink" else m_n)["trunc_think"]
            pmetas[reg]["mean_out_tokens"] = None
        pooled_rows = exp57_rows + labels
        p_arms, p_contrast = analyze_cohort(pooled_rows, pmaps, pmetas, SEED)
        p_trunc = p_arms["native_think"]["trunc_rate"] > 0.20
        p_a, p_b, p_joint = score_primary(p_arms["native_think"], 300, p_trunc)
        pooled = {
            "n_pairs": 300,
            "note": "secondary; includes already-observed Exp 57 preference pairs",
            "arms": {reg: strip_vecs(block) for reg, block in p_arms.items()},
            "preference_native_minus_bare": p_contrast,
            "H58A_pref_bar": p_a,
            "H58B_pref_stable": p_b,
            "H58_joint": p_joint,
        }

    summary = {
        "exp": 58,
        "seed": SEED,
        "model": "Qwen/Qwen3-14B",
        "harness": "vLLM T=0 bf16",
        "n_pairs": 200,
        "n_complete_pairs": n_complete,
        "analysis_n": len(analysis_rows),
        "arms": {reg: strip_vecs(block) for reg, block in arms.items()},
        "preference_native_minus_bare": contrast,
        "H58A_pref_bar": h58a,
        "H58B_pref_stable": h58b,
        "H58_joint": joint,
        "truncation_gt_20pct": trunc_fail,
        "pooled_n300_secondary": pooled,
    }
    (RES / "summary_exp58.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6))
    labels_reg = ["bare_nothink", "native_think"]
    x = np.arange(len(labels_reg))
    pref_ex = [100 * arms[r]["excess_lo"] for r in labels_reg]
    axes[0].bar(x, pref_ex, 0.55, color=["#4c78a8", "#f58518"])
    axes[0].axhline(3.0, color="black", ls="--", lw=0.8)
    axes[0].axhline(0.0, color="gray", ls=":", lw=0.8)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels_reg)
    axes[0].set_ylabel("Conservative excess switches (pp)")
    axes[0].set_title("A. Preference-arm label-swap excess")
    axes[0].grid(True)
    pref_acc = [100 * arms[r]["acc_1call"] for r in labels_reg]
    axes[1].bar(x, pref_acc, 0.55, color=["#4c78a8", "#f58518"])
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels_reg)
    axes[1].set_ylabel("1-call accuracy (%)")
    axes[1].set_title("B. Accuracy vs RewardBench chosen")
    axes[1].grid(True)
    fig.tight_layout()
    fig.savefig(FIG / "fig_exp58_preference_excess.pdf")
    fig.savefig(RES / "fig_exp58_preference_excess.png", dpi=140)
    plt.close()
    print(json.dumps({k: summary[k] for k in (
        "n_complete_pairs", "H58A_pref_bar", "H58B_pref_stable", "H58_joint",
    )}, indent=2))


if __name__ == "__main__":
    main()
