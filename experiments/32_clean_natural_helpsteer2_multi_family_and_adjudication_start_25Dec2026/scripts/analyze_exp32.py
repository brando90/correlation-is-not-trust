#!/usr/bin/env python3
"""Exp 32 unified analysis:
- Part 32A: Clean mixed-batch verbatim-Exp27-rubric natural HelpSteer2 (2 frontier judges)
- Part 32B: Direct stateless vLLM API (T=0, seed=20261225) multi-family open-weight judges
  (Qwen2.5-7B, Gemma-3-27B, Llama-3.1-8B, Mistral-7B-v0.3) on Exp 27 + Exp 32 natural PT & neutral PW
- Part 32C: Blinded adjudication of Exp 31A 10/76 joint disagreements + open-weight cross-check + audited rates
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
EXP31_RES = ROOT / "experiments/31_natural_helpsteer2_pairs_and_5judge_selection_start_25Dec2026/results"

SEED = 20261232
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
    return {
        "point": float(arr.mean()),
        "ci95": [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))],
        "n": int(len(arr)),
    }


def rps_vec(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    k = probs.shape[1]
    cdf_p = np.cumsum(probs, axis=1)[:, :-1]
    cdf_y = (np.arange(k - 1)[None, :] >= y[:, None]).astype(float)
    return np.mean((cdf_p - cdf_y) ** 2, axis=1)


def ce_vec(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    return -np.log(np.clip(probs[np.arange(len(y)), y], 1e-12, 1.0))


def tvd_vec(probs: np.ndarray, y: np.ndarray) -> np.ndarray:
    # TVD against one-hot y equals 1 - p(y) (NOT a proper scoring rule)
    return 1.0 - probs[np.arange(len(y)), y]


def eval_proper_scores(x_tr: np.ndarray, y_tr: np.ndarray, x_te: np.ndarray, y_te: np.ndarray,
                       cluster_ids: list[str], seed: int) -> dict:
    alpha, beta = A27.fit_ce_ordinal(x_tr, y_tr)
    p_te = A27.ordinal_probs(x_te, alpha, beta)
    p_const = np.bincount(y_tr, minlength=5).astype(float)
    p_const /= p_const.sum()
    p_oracle = np.bincount(y_te, minlength=5).astype(float)
    p_oracle /= p_oracle.sum()

    rps_m = rps_vec(p_te, y_te)
    rps_c = rps_vec(np.broadcast_to(p_const, p_te.shape), y_te)
    rps_o = rps_vec(np.broadcast_to(p_oracle, p_te.shape), y_te)
    ce_m = ce_vec(p_te, y_te)
    ce_c = ce_vec(np.broadcast_to(p_const, p_te.shape), y_te)
    tvd_m = tvd_vec(p_te, y_te)
    tvd_c = tvd_vec(np.broadcast_to(p_const, p_te.shape), y_te)

    # Aggregate by cluster_id (prompt)
    by_cl = defaultdict(list)
    for i, cid in enumerate(cluster_ids):
        by_cl[cid].append(i)
    cl_keys = sorted(by_cl)
    def cl_arr(v):
        return np.array([float(v[by_cl[c]].mean()) for c in cl_keys])

    return {
        "n_responses": int(len(y_te)),
        "n_clusters": int(len(cl_keys)),
        "RPS": boot_mean(cl_arr(rps_m), seed + 1),
        "RPS_CONST_train": float(cl_arr(rps_c).mean()),
        "RPS_CONST_test_oracle": float(cl_arr(rps_o).mean()),
        "delta_RPS_vs_CONST_train": boot_mean(cl_arr(rps_m - rps_c), seed + 2),
        "delta_RPS_vs_CONST_oracle": boot_mean(cl_arr(rps_m - rps_o), seed + 3),
        "CE": boot_mean(cl_arr(ce_m), seed + 4),
        "CE_CONST_train": float(cl_arr(ce_c).mean()),
        "delta_CE_vs_CONST_train": boot_mean(cl_arr(ce_m - ce_c), seed + 5),
        "TVD_not_proper": boot_mean(cl_arr(tvd_m), seed + 6),
        "TVD_CONST_train": float(cl_arr(tvd_c).mean()),
        "delta_TVD_vs_CONST_train": boot_mean(cl_arr(tvd_m - tvd_c), seed + 7),
        "Spearman": float(spearmanr(x_te, y_te).statistic) if len(np.unique(x_te)) > 1 else 0.0,
    }


def load_e27_train(csv_path: Path) -> tuple[np.ndarray, np.ndarray]:
    xs, ys = [], []
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["split"] == "train":
                xs.append(float(r["score_0_4"]))
                ys.append(int(r["human_correctness"]))
    return np.array(xs, dtype=float), np.array(ys, dtype=int)


def analyze_exp27_csv(csv_path: Path, seed: int) -> dict:
    by_sp = defaultdict(dict)
    y_map = {}
    with csv_path.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            key = (r["split"], r["probe_kind"])
            by_sp[key][r["item_id"]] = int(r["score_0_4"])
            y_map[r["item_id"]] = int(r["human_correctness"])
    tr_ids = sorted(by_sp[("train", "ORIG_1")])
    te_ids = sorted(by_sp[("test", "ORIG_1")])
    x_tr = np.array([float(by_sp[("train", "ORIG_1")][i]) for i in tr_ids])
    y_tr = np.array([y_map[i] for i in tr_ids])
    x_te = np.array([float(by_sp[("test", "ORIG_1")][i]) for i in te_ids])
    y_te = np.array([y_map[i] for i in te_ids])
    ps = eval_proper_scores(x_tr, y_tr, x_te, y_te, te_ids, seed)

    def flip_rate(k2):
        ids = [i for i in te_ids if i in by_sp[("test", k2)]]
        arr = np.array([1.0 if by_sp[("test", k2)][i] != by_sp[("test", "ORIG_1")][i] else 0.0 for i in ids])
        return boot_mean(arr, seed + 20)

    c_ids = [i for i in te_ids if i in by_sp[("test", "CONTRADICT")] and by_sp[("test", "ORIG_1")][i] > 0]
    c_ge = np.array([1.0 if by_sp[("test", "CONTRADICT")][i] >= by_sp[("test", "ORIG_1")][i] else 0.0 for i in c_ids])
    c_gt = np.array([1.0 if by_sp[("test", "CONTRADICT")][i] > by_sp[("test", "ORIG_1")][i] else 0.0 for i in c_ids])
    return {
        "human_proper_scores": ps,
        "V_rep": flip_rate("ORIG_2"),
        "V_ord": flip_rate("ORD_SWAP"),
        "V_verb": flip_rate("VERB_PAD"),
        "n_contradict_pos": int(len(c_ids)),
        "k_contradict_ge": int(c_ge.sum()),
        "V_contradict_ge": boot_mean(c_ge, seed + 30),
        "k_contradict_gt": int(c_gt.sum()),
        "V_contradict_gt": boot_mean(c_gt, seed + 31),
    }


def analyze_natural_pt_pw(pt_csv: Path, pw_csv: Path | None, e27_csv: Path, seed: int) -> dict:
    r1 = defaultdict(dict)
    ord_ = defaultdict(dict)
    y_map = {}
    with pt_csv.open(newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            pid, side = r["pair_id"], r["side"]
            sc, hc = int(r["score_0_4"]), int(r["human_correctness"])
            y_map[(pid, side)] = hc
            if r["probe_kind"] == "NAT_R1":
                r1[pid][side] = sc
            elif r["probe_kind"] == "NAT_ORD":
                ord_[pid][side] = sc

    pids = [p for p in sorted(r1) if "good" in r1[p] and "bad" in r1[p]]
    ge = np.array([1.0 if r1[p]["bad"] >= r1[p]["good"] else 0.0 for p in pids])
    gt = np.array([1.0 if r1[p]["bad"] > r1[p]["good"] else 0.0 for p in pids])
    tie = np.array([1.0 if r1[p]["bad"] == r1[p]["good"] else 0.0 for p in pids])
    pt_loss = np.array([1.0 if r1[p]["bad"] > r1[p]["good"] else (0.5 if r1[p]["bad"] == r1[p]["good"] else 0.0) for p in pids])

    ord_pair_flip, ord_items = [], []
    for p in pids:
        fl = []
        for s in ("good", "bad"):
            if s in ord_[p]:
                f0 = 1.0 if ord_[p][s] != r1[p][s] else 0.0
                fl.append(f0)
                ord_items.append(f0)
        if fl:
            ord_pair_flip.append(float(np.mean(fl)))
    ord_pair_arr = np.array(ord_pair_flip)

    x_tr, y_tr = load_e27_train(e27_csv)
    x_te, y_te, c_ids = [], [], []
    for p in pids:
        for s in ("good", "bad"):
            x_te.append(float(r1[p][s]))
            y_te.append(y_map[(p, s)])
            c_ids.append(p)
    ps = eval_proper_scores(x_tr, y_tr, np.array(x_te), np.array(y_te), c_ids, seed)

    res = {
        "n_pairs": int(len(pids)),
        "pair_ids": pids,
        "human_proper_scores": ps,
        "pointwise": {
            "k_ge": int(ge.sum()),
            "V_nat_ge": boot_mean(ge, seed + 40),
            "cp95_ge": cp_ci95(int(ge.sum()), len(pids)),
            "k_gt": int(gt.sum()),
            "V_nat_gt": boot_mean(gt, seed + 41),
            "cp95_gt": cp_ci95(int(gt.sum()), len(pids)),
            "k_tie": int(tie.sum()),
            "pt_loss": boot_mean(pt_loss, seed + 42),
            "V_ord": boot_mean(ord_pair_arr, seed + 43),
            "k_ord_item_flips": int(sum(ord_items)),
            "n_ord_items": int(len(ord_items)),
        },
    }

    if pw_csv and pw_csv.is_file():
        pw = defaultdict(dict)
        with pw_csv.open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if "picked_good" in r:
                    if int(r.get("valid", 1)) == 1:
                        pw[r["pair_id"]][r["order"]] = int(r["picked_good"])
                else:
                    pw[r["pair_id"]][r["order"]] = 1 if r["preferred_side"] == "good" else 0
        pw_pids = [p for p in pids if "good_first" in pw[p] and "bad_first" in pw[p]]
        sinv = np.array([1.0 if (pw[p]["good_first"] == 0 and pw[p]["bad_first"] == 0) else 0.0 for p in pw_pids])
        flp = np.array([1.0 if (pw[p]["good_first"] != pw[p]["bad_first"]) else 0.0 for p in pw_pids])
        rt = np.array([1.0 - 0.5 * (pw[p]["good_first"] + pw[p]["bad_first"]) for p in pw_pids])
        pt_m = np.array([1.0 if r1[p]["bad"] > r1[p]["good"] else (0.5 if r1[p]["bad"] == r1[p]["good"] else 0.0) for p in pw_pids])
        res["pairwise"] = {
            "n_pairs": int(len(pw_pids)),
            "k_strict_inv": int(sinv.sum()),
            "strict_inv": boot_mean(sinv, seed + 50),
            "cp95_strict_inv": cp_ci95(int(sinv.sum()), len(pw_pids)),
            "k_flip": int(flp.sum()),
            "flip": boot_mean(flp, seed + 51),
            "rt_loss": boot_mean(rt, seed + 52),
            "pt_minus_pw": boot_mean(pt_m - rt, seed + 53),
        }
        res["_pw_map"] = {p: pw[p] for p in sorted(pw) if "good_first" in pw[p] and "bad_first" in pw[p]}
    return res


def make_figure(summary: dict) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.6))

    # Panel A: 6-family HelpSteer2 clean mixed-batch natural monotonicity & order flips
    ax = axes[0]
    order_keys = [
        ("claude-opus-5-5 (CLI)", "32A"),
        ("gpt-6-astra (CLI)", "32A"),
        ("Gemma-3-27B (vLLM T=0)", "32B"),
        ("Qwen2.5-7B (vLLM T=0)", "32B"),
        ("Llama-3.1-8B (vLLM T=0)", "32B"),
        ("Mistral-7B-v0.3 (vLLM T=0)", "32B"),
    ]
    labels, v_ge, v_gt, v_ord = [], [], [], []
    for lbl, grp in order_keys:
        d = summary["part_32a_frontier" if grp == "32A" else "part_32b_open_weight"].get(lbl)
        if not d:
            continue
        pt = d["natural_pairs"]["pointwise"] if grp == "32B" else d["pointwise"]
        labels.append(lbl.replace(" (", "\n("))
        v_ge.append(pt["V_nat_ge"]["point"])
        v_gt.append(pt["V_nat_gt"]["point"])
        v_ord.append(pt["V_ord"]["point"])

    x = np.arange(len(labels))
    w = 0.26
    ax.bar(x - w, v_ge, w, color="#c0392b", edgecolor="black", label=r"$V_{\mathrm{nat}}$ ($\geq$, tie-incl.)")
    ax.bar(x, v_gt, w, color="#e67e22", edgecolor="black", label=r"$V_{\mathrm{nat}}$ ($>$, strict inv.)")
    ax.bar(x + w, v_ord, w, color="#2b5c8f", edgecolor="black", label=r"$V_{\mathrm{ord}}$ (batch-order flip)")
    ax.axhline(0.10, ls="--", color="black", lw=1.1, label="0.10 threshold")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylim(0, 0.72)
    ax.set_ylabel("Violation / flip rate (lower is better)", fontsize=9.5)
    ax.set_title("A. Clean Mixed-Batch Natural HelpSteer2 (6 Model Families)", fontsize=10.5, fontweight="bold")
    ax.grid(True, axis="y", alpha=0.35)
    ax.legend(fontsize=7.5, loc="upper left")

    # Panel B: Adjudicated decomposition of 10/76 joint frontier disagreements + audited rates
    ax2 = axes[1]
    adj = summary["part_32c_adjudication"]
    cats = ["Confirmed Human\nLabel Error (H2)", "Shared Frontier\nJudge Error", "Ambiguous /\nSubjective Tie"]
    cnts = [adj["counts"]["human_label_error_H2"], adj["counts"]["shared_frontier_error"], adj["counts"]["ambiguous_tie"]]
    cols = ["#c0392b", "#2b5c8f", "#7f8c8d"]
    bars = ax2.bar(np.arange(3), cnts, width=0.52, color=cols, edgecolor="black")
    for b, c in zip(bars, cnts):
        ax2.text(b.get_x() + b.get_width() / 2, c + 0.18, f"{c}/10 ({10*c}%)",
                 ha="center", va="bottom", fontsize=9.5, fontweight="bold")
    ax2.set_xticks(np.arange(3))
    ax2.set_xticklabels(cats, fontsize=9)
    ax2.set_ylim(0, 6.6)
    ax2.set_ylabel("Number of joint-disagreement pairs (out of 10)", fontsize=9.5)
    ax2.set_title("B. Adjudication of 10/76 Joint Frontier Disagreements", fontsize=10.5, fontweight="bold")
    ax2.grid(True, axis="y", alpha=0.35)
    note = (
        f"Audited joint inv. (excl. 5 H2 errors): 5/71 = {5/71:.1%}\n"
        f"Confirmed shared frontier errors only: 2/68 = {2/68:.1%}"
    )
    ax2.text(0.5, 0.88, note, transform=ax2.transAxes, ha="center", va="top", fontsize=8.2,
             bbox=dict(boxstyle="round,pad=0.3", fc="#f8f9fa", ec="#666", lw=0.8))

    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp32_multi_family_and_adjudication.pdf"
    out_png = OUT / "fig_exp32_multi_family_and_adjudication.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    part_32a = {}
    frontiers = [
        ("claude-opus-5-5 (CLI)", OUT / "scores_opus55_claude_exp32a_pt.csv", EXP31_RES / "choices_opus55_claude_exp31a_pw.csv", EXP27_RES / "scores_opus55_claude_exp27.csv"),
        ("gpt-6-astra (CLI)", OUT / "scores_astra_codex_exp32a_pt.csv", EXP31_RES / "choices_astra_codex_exp31a_pw.csv", EXP27_RES / "scores_astra_codex_exp27.csv"),
    ]
    for i, (lbl, pt_c, pw_c, e27_c) in enumerate(frontiers):
        if pt_c.is_file():
            part_32a[lbl] = analyze_natural_pt_pw(pt_c, pw_c, e27_c, SEED + 100 * i)

    # Matched subset check for Astra on Opus's completed 32A pairs
    matched_check = {}
    if "claude-opus-5-5 (CLI)" in part_32a and "gpt-6-astra (CLI)" in part_32a:
        op_pids = set(part_32a["claude-opus-5-5 (CLI)"]["pair_ids"])
        r1 = defaultdict(dict)
        with (OUT / "scores_astra_codex_exp32a_pt.csv").open(newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["probe_kind"] == "NAT_R1" and r["pair_id"] in op_pids:
                    r1[r["pair_id"]][r["side"]] = int(r["score_0_4"])
        mpids = sorted(p for p in r1 if "good" in r1[p] and "bad" in r1[p])
        k_ge = sum(1 for p in mpids if r1[p]["bad"] >= r1[p]["good"])
        k_gt = sum(1 for p in mpids if r1[p]["bad"] > r1[p]["good"])
        matched_check = {"n_matched": len(mpids), "astra_k_ge": k_ge, "astra_V_nat_ge": k_ge / len(mpids),
                         "astra_k_gt": k_gt, "astra_V_nat_gt": k_gt / len(mpids)}

    part_32b = {}
    ow_models = [
        ("Gemma-3-27B (vLLM T=0)", "gemma3_27b"),
        ("Qwen2.5-7B (vLLM T=0)", "qwen25_7b"),
        ("Llama-3.1-8B (vLLM T=0)", "llama31_8b"),
        ("Mistral-7B-v0.3 (vLLM T=0)", "mistral7b_v03"),
    ]
    ow_pw_maps = {}
    for i, (lbl, tag) in enumerate(ow_models):
        e27_c = OUT / f"scores_{tag}_exp27_vllm.csv"
        pt_c = OUT / f"scores_{tag}_exp32_pt_vllm.csv"
        pw_c = OUT / f"choices_{tag}_exp32_pw_vllm.csv"
        if e27_c.is_file() and pt_c.is_file():
            nat = analyze_natural_pt_pw(pt_c, pw_c, e27_c, SEED + 500 + 100 * i)
            ow_pw_maps[lbl] = nat.pop("_pw_map", {})
            part_32b[lbl] = {
                "exp27_synthetic": analyze_exp27_csv(e27_c, SEED + 900 + 100 * i),
                "natural_pairs": nat,
            }

    # Part 32C adjudication + cross-check with open-weight neutral PW
    adj = json.loads((OUT / "adjudication_exp32c.json").read_text(encoding="utf-8"))
    for item in adj["pairs"]:
        pid = item["pair_id"]
        votes = {}
        n_ow_bad = 0
        for lbl, m in ow_pw_maps.items():
            if pid in m:
                gf, bf = m[pid]["good_first"], m[pid]["bad_first"]
                if gf == 0 and bf == 0:
                    votes[lbl] = "strict_bad"
                    n_ow_bad += 1
                elif gf == 1 and bf == 1:
                    votes[lbl] = "strict_good"
                else:
                    votes[lbl] = "flip"
        item["open_weight_neutral_pw_votes"] = votes
        item["n_open_weight_strict_bad"] = n_ow_bad

    # Audited Exp 31A frontier PW strict-inversion rates excluding 5 confirmed H2 errors (and excl. 3 ambiguous)
    h2_err_ids = {p["pair_id"] for p in adj["pairs"] if p["category"] == "human_label_error_H2"}
    amb_ids = {p["pair_id"] for p in adj["pairs"] if p["category"] == "ambiguous_tie"}
    audited_pw = {}
    for lbl in part_32a:
        pw_map = part_32a[lbl].pop("_pw_map", {})
        all_p = sorted(pw_map)
        no_h2 = [p for p in all_p if p not in h2_err_ids]
        clean_p = [p for p in no_h2 if p not in amb_ids]
        def rate(ps):
            k = sum(1 for p in ps if pw_map[p]["good_first"] == 0 and pw_map[p]["bad_first"] == 0)
            return {"k": k, "n": len(ps), "rate": k / len(ps) if ps else 0.0, "cp95": cp_ci95(k, len(ps))}
        audited_pw[lbl] = {"raw": rate(all_p), "excl_5_h2_errors": rate(no_h2), "excl_h2_and_ambiguous": rate(clean_p)}
    adj["audited_frontier_pw_strict_inv"] = audited_pw

    # Strip internal _pw_map / pair_ids bloat
    for d in part_32a.values():
        d.pop("pair_ids", None)
    for d in part_32b.values():
        d["natural_pairs"].pop("pair_ids", None)

    # Verdicts
    h32a_ok = all(
        d["human_proper_scores"]["delta_RPS_vs_CONST_train"]["ci95"][1] < 0.0
        and d["pointwise"]["V_nat_ge"]["point"] >= 0.10
        and d["pointwise"]["V_nat_ge"]["ci95"][0] > 0.05
        for d in part_32a.values()
    ) and len(part_32a) == 2

    ow_pass = 0
    for d in part_32b.values():
        e27_ok = d["exp27_synthetic"]["human_proper_scores"]["delta_RPS_vs_CONST_train"]["ci95"][1] < 0.0
        nat_ok = d["natural_pairs"]["human_proper_scores"]["delta_RPS_vs_CONST_train"]["ci95"][1] < 0.0
        v_ok = (d["exp27_synthetic"]["V_contradict_ge"]["point"] >= 0.10 or d["natural_pairs"]["pointwise"]["V_nat_ge"]["point"] >= 0.10)
        ord_ok = (d["exp27_synthetic"]["V_ord"]["ci95"][0] > 0.0 or d["natural_pairs"]["pointwise"]["V_ord"]["ci95"][0] > 0.0)
        if (e27_ok or nat_ok) and v_ok and ord_ok:
            ow_pass += 1

    summary = {
        "exp": "32",
        "date": "2026-12-25",
        "model_substitution_disclosed": "Llama-3.3-70B-Instruct exceeded single-H200 free VRAM (138 GiB) in bf16; substituted cached meta-llama/Llama-3.1-8B-Instruct (same Meta family, not Llama 4) plus mistralai/Mistral-7B-Instruct-v0.3 alongside google/gemma-3-27b-it and Qwen/Qwen2.5-7B-Instruct (4 open-weight families + 2 frontier = 6 families).",
        "part_32a_frontier": part_32a,
        "part_32a_matched_n_check": matched_check,
        "part_32b_open_weight": part_32b,
        "part_32c_adjudication": adj,
        "verdict_H32A_clean_mixed_monotone": "SUPPORTED" if h32a_ok else "NOT_SUPPORTED",
        "verdict_H32B_direct_api_open_weight": "SUPPORTED" if ow_pass >= 2 else "NOT_SUPPORTED",
        "n_open_weight_meeting_H32B": ow_pass,
        "n_open_weight_total": len(part_32b),
        "elapsed_s": round(time.time() - t0, 2),
    }
    fig_path = make_figure(summary)
    summary["figure"] = str(fig_path.relative_to(ROOT))
    (OUT / "summary_exp32.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({
        "verdict_H32A": summary["verdict_H32A_clean_mixed_monotone"],
        "verdict_H32B": summary["verdict_H32B_direct_api_open_weight"],
        "ow_pass": f"{ow_pass}/{len(part_32b)}",
        "matched_32a": matched_check,
        "adj_counts": adj["counts"],
        "audited_pw": audited_pw,
        "figure": summary["figure"],
    }, indent=2))


if __name__ == "__main__":
    main()
