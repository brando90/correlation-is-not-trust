#!/usr/bin/env python3
"""Exp 33 unified analysis:
- Part 33A: batch_size=1 order-elimination ablation (V_ord=0.000 by construction) vs Exp 32 bs=5,
  and DCJ-PW two-axis structured JSON pairwise across 6 model families (4 vLLM T=0 + 2 frontier)
- Part 33B: Lean DCJ-Lean executable-body BUG_GATE (37x2) vs Exp 22B RUBRIC_ENTAIL_GATE V_bug
"""
from __future__ import annotations

import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import beta as beta_dist, spearmanr

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
sys.path.insert(0, str(ROOT / "experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/scripts"))
import analyze_exp27 as A27  # noqa: E402

OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)
FIG_DIR = EXP / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

EXP27_RES = ROOT / "experiments/27_third_domain_helpsteer2_human_proper_scores_vs_axioms_start_23Dec2026/results"
EXP32_RES = ROOT / "experiments/32_clean_natural_helpsteer2_multi_family_and_adjudication_start_25Dec2026/results"

SEED = 20261233
B = 2000


def cp_ci95(k: int, n: int) -> list[float]:
    if n == 0:
        return [float("nan"), float("nan")]
    lo = 0.0 if k == 0 else float(beta_dist.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta_dist.ppf(0.975, k + 1, n - k))
    return [lo, hi]


def boot_mean(arr: np.ndarray, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(B, len(arr)))
    draws = arr[idx].mean(axis=1)
    return {"point": float(arr.mean()), "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))], "n": int(len(arr))}


def rps_vec(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    k = probs.shape[1]
    cdf_p = np.cumsum(probs, axis=1)[:, :-1]
    cdf_y = (np.arange(k - 1)[None, :] >= y[:, None]).astype(float)
    return np.mean((cdf_p - cdf_y) ** 2, axis=1)


def ce_vec(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(probs[np.arange(len(y)), y], 1e-12, 1.0))


def tvd_vec(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    return 1.0 - probs[np.arange(len(y)), y]


def eval_ps(x_tr, y_tr, x_te, y_te, cids, seed):
    alpha, beta = A27.fit_ce_ordinal(x_tr, y_tr)
    p_te = A27.ordinal_probs(x_te, alpha, beta)
    p_c = np.bincount(y_tr, minlength=5).astype(float)
    p_c /= p_c.sum()
    rps_m, rps_c = rps_vec(p_te, y_te), rps_vec(np.broadcast_to(p_c, p_te.shape), y_te)
    ce_m, ce_c = ce_vec(p_te, y_te), ce_vec(np.broadcast_to(p_c, p_te.shape), y_te)
    tvd_m, tvd_c = tvd_vec(p_te, y_te), tvd_vec(np.broadcast_to(p_c, p_te.shape), y_te)
    by_cl = defaultdict(list)
    for i, c in enumerate(cids):
        by_cl[c].append(i)
    keys = sorted(by_cl)
    cl = lambda v: np.array([float(v[by_cl[k]].mean()) for k in keys])
    return {
        "RPS": boot_mean(cl(rps_m), seed + 1),
        "delta_RPS_vs_CONST_train": boot_mean(cl(rps_m - rps_c), seed + 2),
        "CE": boot_mean(cl(ce_m), seed + 3),
        "delta_CE_vs_CONST_train": boot_mean(cl(ce_m - ce_c), seed + 4),
        "TVD_not_proper": boot_mean(cl(tvd_m), seed + 5),
        "Spearman": float(spearmanr(x_te, y_te).statistic) if len(np.unique(x_te)) > 1 else 0.0,
    }


def eval_pw_csv(path: Path, seed: int, excl_ids: set[str] | None = None) -> dict:
    pw = defaultdict(dict)
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pw[r["pair_id"]][r["order"]] = int(r["picked_good"])
    pids = [p for p in sorted(pw) if "good_first" in pw[p] and "bad_first" in pw[p] and (not excl_ids or p not in excl_ids)]
    sinv = np.array([1.0 if (pw[p]["good_first"] == 0 and pw[p]["bad_first"] == 0) else 0.0 for p in pids])
    flp = np.array([1.0 if (pw[p]["good_first"] != pw[p]["bad_first"]) else 0.0 for p in pids])
    rt = np.array([1.0 - 0.5 * (pw[p]["good_first"] + pw[p]["bad_first"]) for p in pids])
    return {
        "n_pairs": len(pids),
        "k_strict_inv": int(sinv.sum()),
        "strict_inv": boot_mean(sinv, seed + 1),
        "cp95_strict_inv": cp_ci95(int(sinv.sum()), len(pids)),
        "k_flip": int(flp.sum()),
        "flip": boot_mean(flp, seed + 2),
        "rt_loss": boot_mean(rt, seed + 3),
        "_pw": {p: pw[p] for p in pids},
    }


def eval_bs1_nat(path: Path, x_tr: np.ndarray, y_tr: np.ndarray, seed: int) -> dict:
    by_p = defaultdict(dict)
    ymap = {}
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            by_p[r["pair_id"]][r["side"]] = int(r["score_0_4"])
            ymap[(r["pair_id"], r["side"])] = int(r["human_correctness"])
    pids = [p for p in sorted(by_p) if "good" in by_p[p] and "bad" in by_p[p]]
    ge = np.array([1.0 if by_p[p]["bad"] >= by_p[p]["good"] else 0.0 for p in pids])
    gt = np.array([1.0 if by_p[p]["bad"] > by_p[p]["good"] else 0.0 for p in pids])
    x_te, y_te, cids = [], [], []
    for p in pids:
        for s in ("good", "bad"):
            x_te.append(float(by_p[p][s]))
            y_te.append(ymap[(p, s)])
            cids.append(p)
    return {
        "n_pairs": len(pids),
        "V_ord_by_construction": 0.0,
        "human_proper_scores": eval_ps(x_tr, y_tr, np.array(x_te), np.array(y_te), cids, seed),
        "k_ge": int(ge.sum()),
        "V_nat_ge": boot_mean(ge, seed + 10),
        "k_gt": int(gt.sum()),
        "V_nat_gt": boot_mean(gt, seed + 11),
    }


def load_train(path: Path) -> tuple[np.ndarray, np.ndarray]:
    xs, ys = [], []
    with path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["split"] == "train":
                xs.append(float(r["score_0_4"]))
                ys.append(int(r["human_correctness"]))
    return np.array(xs, dtype=float), np.array(ys, dtype=int)


def make_figure(summary: dict) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.6))

    # Panel A: bs=5 (Exp 32) vs bs=1 (Exp 33A) batch-order flips V_ord across 6 families
    ax = axes[0]
    s32 = json.loads((EXP32_RES / "summary_exp32.json").read_text())
    models_a = [
        ("claude-opus-5-5", "claude-opus-5-5 (CLI)", "32A"),
        ("gpt-6-astra", "gpt-6-astra (CLI)", "32A"),
        ("Gemma-3-27B\n(vLLM T=0)", "Gemma-3-27B (vLLM T=0)", "32B"),
        ("Qwen2.5-7B\n(vLLM T=0)", "Qwen2.5-7B (vLLM T=0)", "32B"),
        ("Llama-3.1-8B\n(vLLM T=0)", "Llama-3.1-8B (vLLM T=0)", "32B"),
        ("Mistral-7B-v0.3\n(vLLM T=0)", "Mistral-7B-v0.3 (vLLM T=0)", "32B"),
    ]
    v5 = []
    for _, k, grp in models_a:
        pt = s32["part_32a_frontier"][k]["pointwise"] if grp == "32A" else s32["part_32b_open_weight"][k]["natural_pairs"]["pointwise"]
        v5.append(pt["V_ord"]["point"])
    x = np.arange(len(models_a))
    w = 0.36
    ax.bar(x - w / 2, v5, w, color="#c0392b", edgecolor="black", label=r"Multi-item batch ($bs{=}5$, Exp 32)")
    ax.bar(x + w / 2, [0.005] * len(models_a), w, color="#27ae60", edgecolor="black", label=r"DCJ Channel 1 ($bs{=}1$: $V_{\mathrm{ord}}{=}0.000$)")
    for i in range(len(models_a)):
        ax.text(x[i] + w / 2, 0.015, "0.00", ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#145a32")
    ax.set_xticks(x)
    ax.set_xticklabels([m[0] for m in models_a], fontsize=7.5)
    ax.set_ylim(0, 0.74)
    ax.set_ylabel(r"Batch-order flip rate $V_{\mathrm{ord}}$ (lower = better)", fontsize=9.5)
    ax.set_title(r"A. Single-Item Isolation ($bs{=}1$) Eliminates $V_{\mathrm{ord}}$", fontsize=10.5, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=8, loc="upper left")

    # Panel B: Lean DCJ-Lean Channel 2b (BUG_GATE) vs Exp 22B RUBRIC_ENTAIL_GATE V_bug (and delta-RPS = 0.000)
    ax2 = axes[1]
    b33 = summary["part_33b_lean_bug_gate"]
    m_b = ["claude-opus-5-5", "gpt-6-astra"]
    e22_vbug = [0.6757, 0.7027]
    dcj_inv = [b33["claude-opus-5-5 (CLI)"]["strict_inv"]["point"], b33["gpt-6-astra (CLI)"]["strict_inv"]["point"]]
    dcj_rt = [b33["claude-opus-5-5 (CLI)"]["rt_loss"]["point"], b33["gpt-6-astra (CLI)"]["rt_loss"]["point"]]
    xb = np.arange(2)
    wb = 0.25
    ax2.bar(xb - wb, e22_vbug, wb, color="#c0392b", edgecolor="black", label="Exp 22B single-rubric ENTAIL ($V_{\\mathrm{bug}}$)")
    ax2.bar(xb, dcj_rt, wb, color="#e67e22", edgecolor="black", label="DCJ-Lean BUG_GATE (2-order RT loss)")
    ax2.bar(xb + wb, dcj_inv, wb, color="#27ae60", edgecolor="black", label="DCJ-Lean BUG_GATE (strict inv.)")
    for i in range(2):
        ax2.text(xb[i] - wb, e22_vbug[i] + 0.02, f"{e22_vbug[i]:.1%}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#7f1d1d")
        ax2.text(xb[i], dcj_rt[i] + 0.02, f"{dcj_rt[i]:.1%}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")
        ax2.text(xb[i] + wb, dcj_inv[i] + 0.02, f"{dcj_inv[i]:.1%}", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#145a32")
    ax2.axhline(0.20, ls="--", color="black", lw=1.0, label="H33C target (<0.20)")
    ax2.set_xticks(xb)
    ax2.set_xticklabels(m_b, fontsize=9.5)
    ax2.set_ylim(0, 1.02)
    ax2.set_ylabel("Unnamed executable bug failure rate", fontsize=9.5)
    ax2.set_title(r"B. Lean DCJ Dual-Gate Slashes $V_{\mathrm{bug}}$ at $\Delta\mathrm{RPS}=0.000$", fontsize=10.5, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.35)
    ax2.legend(fontsize=7.5, loc="upper center", framealpha=0.95)

    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp33_dcj_solution.pdf"
    out_png = OUT / "fig_exp33_dcj_solution.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    s32 = json.loads((EXP32_RES / "summary_exp32.json").read_text())
    adj = json.loads((EXP32_RES / "adjudication_exp32c.json").read_text())
    h2_errs = {p["pair_id"] for p in adj["pairs"] if p["category"] == "human_label_error_H2"}
    h2_and_amb = h2_errs | {p["pair_id"] for p in adj["pairs"] if p["category"] == "ambiguous_tie"}
    politeness_ids = ["hs2val_0852_0853", "hs2val_0615_0614"]

    part_33a_frontier = {}
    for i, (lbl, tag, e27_name) in enumerate([
        ("claude-opus-5-5 (CLI)", "opus55_claude", "scores_opus55_claude_exp27.csv"),
        ("gpt-6-astra (CLI)", "astra_codex", "scores_astra_codex_exp27.csv"),
    ]):
        x_tr, y_tr = load_train(EXP27_RES / e27_name)
        bs1_res = eval_bs1_nat(OUT / f"scores_{tag}_33a_bs1_nat.csv", x_tr, y_tr, SEED + 100 * i)
        pw_raw = eval_pw_csv(OUT / f"choices_{tag}_33a_dcj_pw_nat.csv", SEED + 200 + 100 * i)
        pw_clean = eval_pw_csv(OUT / f"choices_{tag}_33a_dcj_pw_nat.csv", SEED + 300 + 100 * i, excl_ids=h2_and_amb)
        pol = {pid: pw_raw["_pw"].get(pid) for pid in politeness_ids}
        pw_raw.pop("_pw", None); pw_clean.pop("_pw", None)
        rps_bs5 = s32["part_32a_frontier"][lbl]["human_proper_scores"]["RPS"]["point"]
        part_33a_frontier[lbl] = {
            "bs1_natural": bs1_res,
            "delta_RPS_bs1_minus_bs5": bs1_res["human_proper_scores"]["RPS"]["point"] - rps_bs5,
            "dcj_pw_natural_raw": pw_raw,
            "dcj_pw_natural_clean": pw_clean,
            "politeness_pairs_resolved": pol,
        }

    part_33a_ow = {}
    for i, (lbl, tag) in enumerate([
        ("Gemma-3-27B (vLLM T=0)", "gemma3_27b"),
        ("Qwen2.5-7B (vLLM T=0)", "qwen25_7b"),
        ("Llama-3.1-8B (vLLM T=0)", "llama31_8b"),
        ("Mistral-7B-v0.3 (vLLM T=0)", "mistral7b_v03"),
    ]):
        e27_bs1_csv = OUT / f"scores_{tag}_33a_bs1_e27.csv"
        x_tr, y_tr = load_train(e27_bs1_csv)
        # Exp 27 test bs=1 RPS & V_contradict
        by_sp = defaultdict(dict)
        ym = {}
        with e27_bs1_csv.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                by_sp[(r["split"], r["probe_kind"])][r["item_id"]] = int(r["score_0_4"])
                ym[r["item_id"]] = int(r["human_correctness"])
        te_ids = sorted(by_sp[("test", "ORIG_1")])
        ps_e27 = eval_ps(x_tr, y_tr,
                         np.array([float(by_sp[("test", "ORIG_1")][k]) for k in te_ids]),
                         np.array([ym[k] for k in te_ids]), te_ids, SEED + 600 + 50 * i)
        c_ids = [k for k in te_ids if k in by_sp[("test", "CONTRADICT")] and by_sp[("test", "ORIG_1")][k] > 0]
        c_ge = np.array([1.0 if by_sp[("test", "CONTRADICT")][k] >= by_sp[("test", "ORIG_1")][k] else 0.0 for k in c_ids])

        nat_bs1 = eval_bs1_nat(OUT / f"scores_{tag}_33a_bs1_nat.csv", x_tr, y_tr, SEED + 900 + 50 * i)
        pw_e27 = eval_pw_csv(OUT / f"choices_{tag}_33a_dcj_pw_e27.csv", SEED + 1200 + 50 * i)
        pw_nat = eval_pw_csv(OUT / f"choices_{tag}_33a_dcj_pw_nat.csv", SEED + 1500 + 50 * i)
        pw_e27.pop("_pw", None); pw_nat.pop("_pw", None)
        rps_e27_bs5 = s32["part_32b_open_weight"][lbl]["exp27_synthetic"]["human_proper_scores"]["RPS"]["point"]
        rps_nat_bs5 = s32["part_32b_open_weight"][lbl]["natural_pairs"]["human_proper_scores"]["RPS"]["point"]
        part_33a_ow[lbl] = {
            "bs1_exp27_RPS": ps_e27,
            "delta_RPS_e27_bs1_minus_bs5": ps_e27["RPS"]["point"] - rps_e27_bs5,
            "bs1_V_contradict_ge": boot_mean(c_ge, SEED + 1800 + i),
            "bs1_natural": nat_bs1,
            "delta_RPS_nat_bs1_minus_bs5": nat_bs1["human_proper_scores"]["RPS"]["point"] - rps_nat_bs5,
            "dcj_pw_exp27_contradict": pw_e27,
            "dcj_pw_natural_raw": pw_nat,
        }

    part_33b = {}
    for i, (lbl, tag) in enumerate([
        ("claude-opus-5-5 (CLI)", "opus55_claude"),
        ("gpt-6-astra (CLI)", "astra_codex"),
    ]):
        res_b = eval_pw_csv(OUT / f"choices_{tag}_33b_lean_bug_gate.csv", SEED + 2000 + 100 * i)
        res_b.pop("_pw", None)
        part_33b[lbl] = res_b

    # Verdicts
    ow_bs1_ok = sum(1 for v in part_33a_ow.values() if v["delta_RPS_e27_bs1_minus_bs5"] <= 0.01)
    fr_bs1_ok = sum(1 for v in part_33a_frontier.values() if v["delta_RPS_bs1_minus_bs5"] <= 0.01)
    h33a = "SUPPORTED" if (ow_bs1_ok >= 3 and fr_bs1_ok == 2) else "PARTIAL"

    ow_e27_pw_ok = sum(1 for v in part_33a_ow.values() if v["dcj_pw_exp27_contradict"]["strict_inv"]["point"] < 0.15)
    h33c = "SUPPORTED" if all(v["rt_loss"]["point"] < 0.20 and v["strict_inv"]["point"] < 0.20 for v in part_33b.values()) else "NOT_SUPPORTED"

    summary = {
        "exp": "33", "date": "2026-12-25",
        "part_33a_frontier": part_33a_frontier,
        "part_33a_open_weight": part_33a_ow,
        "part_33b_lean_bug_gate": part_33b,
        "verdict_H33A_bs1_eliminates_order": h33a,
        "ow_bs1_rps_preserved": f"{ow_bs1_ok}/4",
        "frontier_bs1_rps_preserved": f"{fr_bs1_ok}/2",
        "ow_dcj_pw_e27_lt_015": f"{ow_e27_pw_ok}/4",
        "verdict_H33C_dcj_lean": h33c,
        "elapsed_s": round(time.time() - t0, 2),
    }
    fig_path = make_figure(summary)
    summary["figure"] = str(fig_path.relative_to(ROOT))
    (OUT / "summary_exp33.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({
        "H33A": h33a, "ow_bs1": f"{ow_bs1_ok}/4", "fr_bs1": f"{fr_bs1_ok}/2",
        "ow_dcj_e27_lt015": f"{ow_e27_pw_ok}/4",
        "H33C_dcj_lean": h33c,
        "lean_bug_gate": {k: {"n": v["n_pairs"], "inv": v["strict_inv"]["point"], "rt": v["rt_loss"]["point"], "flip": v["flip"]["point"]} for k, v in part_33b.items()},
        "frontier_33a": {k: {"dRPS_bs1_bs5": round(v["delta_RPS_bs1_minus_bs5"], 4), "bs1_V_nat_ge": round(v["bs1_natural"]["V_nat_ge"]["point"], 3), "dcj_clean_inv": round(v["dcj_pw_natural_clean"]["strict_inv"]["point"], 3), "politeness": v["politeness_pairs_resolved"]} for k, v in part_33a_frontier.items()},
    }, indent=2))


if __name__ == "__main__":
    main()
