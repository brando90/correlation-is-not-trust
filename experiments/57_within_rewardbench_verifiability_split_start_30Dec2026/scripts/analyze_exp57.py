#!/usr/bin/env python3
"""Exp 57 analyzer: within-RewardBench verifiability split under a shared preference prompt."""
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
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(parents=True, exist_ok=True)

SEED = 2026123057
B_BOOT = 10000
BONF_M = 3
BONF_Q = (0.025 / BONF_M, 1.0 - 0.025 / BONF_M)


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


def eval_arm(rows, rmap, boot):
    N = len(rows)
    sw_lo, sw_hi, sw_obs, rep_obs = [np.zeros(N) for _ in range(4)]
    acc_1, acc_1_lo, acc_1_hi, acc_4 = [np.zeros(N) for _ in range(4)]
    strict_inv = np.zeros(N)
    valid_calls, trunc_calls = 0, 0
    is_math = np.array([r["subset"] == "math-prm" for r in rows])
    is_code = np.array([r["subset"] == "hep-python" for r in rows])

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
        "trunc_rate": trunc_calls / (5 * N),
        "label_exchange_rate": float(sw_obs.mean()),
        "identical_repeat_rate": float(rep_obs.mean()),
        "excess_lo": float(sw_lo.mean()),
        "excess_hi": float(sw_hi.mean()),
        "excess_ci95": sw_ci,
        "excess_bonf_m3_ci95": sw_bonf,
        "acc_1call": float(acc_1.mean()),
        "acc_1call_ci95": acc_ci,
        "acc_1call_id_bounds": [float(acc_1_lo.mean()), float(acc_1_hi.mean())],
        "acc_4way_hard": float(acc_4.mean()),
        "strict_inv": f"{int(strict_inv.sum())}/{N}",
        "strict_inv_cp95": cp95(int(strict_inv.sum()), N),
        "acc_math_1call": float(acc_1[is_math].mean()) if is_math.any() else None,
        "acc_code_1call": float(acc_1[is_code].mean()) if is_code.any() else None,
        "h57a_status": "RETAINED" if sw_bonf[0] > 0.03 else "ELIMINATED_OR_NOT_ESTABLISHED",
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
        "delta_acc_1call_bonf_m3_ci95": [
            float(np.quantile(dacc[boot].mean(axis=1), BONF_Q[0])),
            float(np.quantile(dacc[boot].mean(axis=1), BONF_Q[1])),
        ],
        "delta_acc_1call_id_bounds": [float(dacc_lo.mean()), float(dacc_hi.mean())],
        "delta_excess_ci95": [
            float(np.quantile(dsw_lo[boot].mean(axis=1), 0.025)),
            float(np.quantile(dsw_hi[boot].mean(axis=1), 0.975)),
        ],
        "delta_excess_bonf_m3_ci95": [
            float(np.quantile(dsw_lo[boot].mean(axis=1), BONF_Q[0])),
            float(np.quantile(dsw_hi[boot].mean(axis=1), BONF_Q[1])),
        ],
    }


def cross_arm_excess(pref_block, ver_block, boot_pref, boot_ver):
    d_lo = pref_block["_vecs"]["sw_lo"].mean() - ver_block["_vecs"]["sw_hi"].mean()
    d_hi = pref_block["_vecs"]["sw_hi"].mean() - ver_block["_vecs"]["sw_lo"].mean()
    pref_lo = pref_block["_vecs"]["sw_lo"]
    pref_hi = pref_block["_vecs"]["sw_hi"]
    ver_lo = ver_block["_vecs"]["sw_lo"]
    ver_hi = ver_block["_vecs"]["sw_hi"]
    boot_d_lo = pref_lo[boot_pref].mean(axis=1) - ver_hi[boot_ver].mean(axis=1)
    boot_d_hi = pref_hi[boot_pref].mean(axis=1) - ver_lo[boot_ver].mean(axis=1)
    return {
        "delta_excess_lo_minus_hi": float(d_lo),
        "delta_excess_hi_minus_lo": float(d_hi),
        "delta_excess_ci95": [
            float(np.quantile(boot_d_lo, 0.025)),
            float(np.quantile(boot_d_hi, 0.975)),
        ],
        "delta_excess_bonf_m3_ci95": [
            float(np.quantile(boot_d_lo, BONF_Q[0])),
            float(np.quantile(boot_d_hi, BONF_Q[1])),
        ],
    }


def strip_vecs(block):
    out = dict(block)
    out.pop("_vecs", None)
    return out


def main():
    ver_rows = list(csv.DictReader((RES / "verifiable_labels_100.csv").open(newline="", encoding="utf-8")))
    pref_rows = list(csv.DictReader((RES / "preference_labels_100.csv").open(newline="", encoding="utf-8")))
    rng = np.random.default_rng(SEED)
    boot_ver = rng.integers(0, len(ver_rows), size=(B_BOOT, len(ver_rows)))
    boot_pref = rng.integers(0, len(pref_rows), size=(B_BOOT, len(pref_rows)))

    arms = {}
    for arm, rows, boot in (
        ("verifiable", ver_rows, boot_ver),
        ("preference", pref_rows, boot_pref),
    ):
        arms[arm] = {}
        for reg in ("bare_nothink", "native_think"):
            path = RES / f"{arm}_qwen3_14b_{reg}.csv"
            rmap, meta = load_choice_map(path)
            block = eval_arm(rows, rmap, boot)
            block.update(meta)
            arms[arm][reg] = block

    contrasts = {
        "verifiable_native_minus_bare": paired_regime(
            arms["verifiable"]["native_think"], arms["verifiable"]["bare_nothink"], boot_ver
        ),
        "preference_native_minus_bare": paired_regime(
            arms["preference"]["native_think"], arms["preference"]["bare_nothink"], boot_pref
        ),
        "native_think_pref_minus_ver_excess": cross_arm_excess(
            arms["preference"]["native_think"], arms["verifiable"]["native_think"], boot_pref, boot_ver
        ),
        "bare_nothink_pref_minus_ver_excess": cross_arm_excess(
            arms["preference"]["bare_nothink"], arms["verifiable"]["bare_nothink"], boot_pref, boot_ver
        ),
    }

    h57a = arms["preference"]["native_think"]["h57a_status"]
    h57b_ci = contrasts["verifiable_native_minus_bare"]["delta_acc_1call_bonf_m3_ci95"]
    h57b = "SUPPORTED" if h57b_ci[0] > 0 else "NOT_SUPPORTED"
    h57c_ci = contrasts["native_think_pref_minus_ver_excess"]["delta_excess_bonf_m3_ci95"]
    h57c = "SUPPORTED" if h57c_ci[0] > 0 else "NOT_SUPPORTED"
    trunc_fail = (
        arms["preference"]["native_think"]["trunc_rate"] > 0.20
        or arms["verifiable"]["native_think"]["trunc_rate"] > 0.20
    )
    if trunc_fail:
        # PREREG: failing primary claims after worst-case imputation are
        # ELIMINATED_OR_NOT_ESTABLISHED rather than confirmed from complete-case diagnostics.
        if h57a != "RETAINED":
            h57a = "ELIMINATED_OR_NOT_ESTABLISHED"
        if h57b != "SUPPORTED":
            h57b = "ELIMINATED_OR_NOT_ESTABLISHED"
        if h57c != "SUPPORTED":
            h57c = "ELIMINATED_OR_NOT_ESTABLISHED"
    h57_joint = "SUPPORTED" if (h57a == "RETAINED" and h57b == "SUPPORTED" and h57c == "SUPPORTED") else "NOT_SUPPORTED"

    summary = {
        "exp": 57,
        "seed": SEED,
        "model": "Qwen/Qwen3-14B",
        "harness": "vLLM T=0 bf16",
        "arms": {
            arm: {reg: strip_vecs(block) for reg, block in regs.items()}
            for arm, regs in arms.items()
        },
        "contrasts": contrasts,
        "H57A_pref_persistence": h57a,
        "H57B_verifiable_accuracy": h57b,
        "H57C_switch_dissociation": h57c,
        "H57_joint": h57_joint,
        "truncation_gt_20pct": trunc_fail,
    }
    (RES / "summary_exp57.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.6))
    labels = ["bare_nothink", "native_think"]
    x = np.arange(len(labels))
    w = 0.35
    pref_ex = [100 * arms["preference"][r]["excess_lo"] for r in labels]
    ver_ex = [100 * arms["verifiable"][r]["excess_lo"] for r in labels]
    axes[0].bar(x - w / 2, pref_ex, w, label="preference")
    axes[0].bar(x + w / 2, ver_ex, w, label="verifiable")
    axes[0].axhline(3.0, color="black", ls="--", lw=0.8)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(labels)
    axes[0].set_ylabel("Conservative excess switches (pp)")
    axes[0].set_title("A. Label-swap excess")
    axes[0].grid(True)
    axes[0].legend()
    pref_acc = [100 * arms["preference"][r]["acc_1call"] for r in labels]
    ver_acc = [100 * arms["verifiable"][r]["acc_1call"] for r in labels]
    axes[1].bar(x - w / 2, pref_acc, w, label="preference")
    axes[1].bar(x + w / 2, ver_acc, w, label="verifiable")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(labels)
    axes[1].set_ylabel("1-call accuracy (%)")
    axes[1].set_title("B. Accuracy vs RewardBench chosen")
    axes[1].grid(True)
    axes[1].legend()
    fig.tight_layout()
    fig.savefig(FIG / "fig_exp57_verifiability_split.pdf")
    fig.savefig(RES / "fig_exp57_verifiability_split.png", dpi=140)
    plt.close()
    print(json.dumps({k: summary[k] for k in (
        "H57A_pref_persistence", "H57B_verifiable_accuracy",
        "H57C_switch_dissociation", "H57_joint",
    )}, indent=2))


if __name__ == "__main__":
    main()
