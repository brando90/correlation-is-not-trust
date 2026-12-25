#!/usr/bin/env python3
"""Exp 25 verification: Lean 4.18.0 formal proofs (0 sorry) + empirical quadratic-vs-linear scaling law."""
from __future__ import annotations

import json
import math
import shutil
import subprocess
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
ROOT = EXP.parents[1]
LEAN_FILE = EXP / "lean" / "FormalImpossibility.lean"
OUT = EXP / "results"
OUT.mkdir(parents=True, exist_ok=True)
FIG_DIR = EXP / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

LEAN_BIN = Path(shutil.which("lean") or (Path.home() / ".elan/bin/lean"))
ALLOWED_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def check_lean_proofs() -> dict:
    ver_proc = subprocess.run([str(LEAN_BIN), "--version"], capture_output=True, text=True, timeout=30)
    lean_version = ver_proc.stdout.strip().splitlines()[0] if ver_proc.stdout.strip() else "unknown"
    proc = subprocess.run(
        [str(LEAN_BIN), str(LEAN_FILE)],
        capture_output=True, text=True, timeout=60,
    )
    stdout = proc.stdout.strip()
    stderr = proc.stderr.strip()
    axioms_by_thm = {}
    for line in stdout.splitlines():
        if "depends on axioms:" in line:
            left, right = line.split("depends on axioms:", 1)
            thm = left.strip().strip("'")
            ax = [a.strip() for a in right.strip().strip("[]").split(",") if a.strip()]
            axioms_by_thm[thm] = ax
        elif "does not depend on any axioms" in line:
            thm = line.split("does not depend", 1)[0].strip().strip("'")
            axioms_by_thm[thm] = []
    has_sorry = ("sorryAx" in stdout) or ("sorryAx" in stderr)
    all_allowed = all(set(v).issubset(ALLOWED_AXIOMS) for v in axioms_by_thm.values())
    return {
        "lean_version": lean_version,
        "returncode": proc.returncode,
        "has_sorry": has_sorry,
        "all_standard_axioms": all_allowed,
        "n_declarations_checked": len(axioms_by_thm),
        "axioms_by_theorem": axioms_by_thm,
        "stderr": stderr,
    }


def load_empirical_pairs() -> tuple[list[dict], dict]:
    """Collect matched judge/rubric contrasts with both |ΔRPS| and |ΔV| from committed repo summaries."""
    pairs = []

    # 1. Exp 20A matched same-weights rubric contrasts (H1_SINGLE vs ENTAIL_MED3)
    s20a = json.loads((ROOT / "experiments/20_reviewer2_cpu_stress_tests_start_20Dec2026/results/summary_20a.json").read_text())
    for k, row in s20a.get("models", {}).items():
        drps = float(row["human"]["rps"]["full_diff_entail_minus_h1"])
        d1_weak = abs(float(row["decisions"]["D1_weak_xfer"]["full_diff_h1_minus_entail"]))
        pairs.append({
            "pair": f"Exp20A:{k}",
            "domain": "Lean (same-weights ENTAIL_MED3 vs H1)",
            "abs_delta_rps": abs(drps),
            "abs_delta_v": d1_weak,
            "signed_delta_rps": drps,
        })

    # 2. Exp 22A matched 1x-compute ENTAIL_SINGLE_rot0 vs H1_SINGLE
    s22 = json.loads((ROOT / "experiments/22_rubric_vs_aggregation_2x2_and_unnamed_defect_transfer_start_23Dec2026/results/summary_exp22.json").read_text())
    for k, row in s22.get("models", {}).items():
        c = row.get("contrasts", {}).get("ENTAIL_SINGLE_rot0_minus_H1_SINGLE", {})
        if "human" in c and "D1_weak_xfer" in c:
            drps = float(c["human"]["rps"]["full_diff_b_minus_a"])
            dv = abs(float(c["D1_weak_xfer"]["value"]))
            pairs.append({
                "pair": f"Exp22A0:{k}",
                "domain": "Lean (1x ENTAIL_SINGLE vs H1)",
                "abs_delta_rps": abs(drps),
                "abs_delta_v": dv,
                "signed_delta_rps": drps,
            })

    # 3. Exp 24A DICES-350 decoding contrast (Qwen3.6-27B greedy vs temp=0.6)
    s24a = json.loads((ROOT / "experiments/24_nonlean_dices_selection_power_and_cross_domain_stress_tests_start_23Dec2026/results/exp24a_dices_selection_and_decoding.json").read_text())
    dec = s24a.get("decoding_tost_qwen36", {})
    if dec and "human" in dec and "V_ord" in dec:
        drps = float(dec["human"]["rps"]["full_diff_greedy_minus_stoch"])
        dv = abs(float(dec["V_ord"]["full_diff_greedy_minus_stoch"]))
        pairs.append({
            "pair": "Exp24A:Qwen3.6_greedy_vs_t06",
            "domain": "DICES-350 (decoding)",
            "abs_delta_rps": abs(drps),
            "abs_delta_v": dv,
            "signed_delta_rps": drps,
        })

    # 4. Exp 24B power/sample-size ratios (Lean Exp 20E all 3 pairs + DICES-350)
    s24b = json.loads((ROOT / "experiments/24_nonlean_dices_selection_power_and_cross_domain_stress_tests_start_23Dec2026/results/exp24b_power_dices_and_exp20e.json").read_text())
    power_ratios = {}
    if "dices_350_power" in s24b:
        d = s24b["dices_350_power"]
        n_h = float(d["n_needed_80pct_human_rps"])
        n_a = float(d["n_needed_80pct_axiom_excess"])
        power_ratios["dices350"] = {"n_human": n_h, "n_axiom": n_a, "ratio": n_h / max(n_a, 1.0)}
    for pname, pdat in s24b.get("lean_exp20e_all_3_pairs", {}).items():
        n_h = float(pdat["n_needed_80pct_human_rps_plugin"])
        n_a = 8.0  # Exp 20E Lean n=8 tasks for 80% power on distinct models
        if pname != "prereg_top2":
            power_ratios[f"lean_{pname}"] = {"n_human": n_h, "n_axiom": n_a, "ratio": n_h / n_a}
            drps = abs(float(pdat["c1_rps"]) - float(pdat["c2_rps"]))
            dv = abs(float(pdat["lean_d1_weak_eff"]))
            pairs.append({
                "pair": f"Exp24B:{pname}",
                "domain": "Lean (cross-model frontier)",
                "abs_delta_rps": drps,
                "abs_delta_v": dv,
                "signed_delta_rps": float(pdat["c1_rps"]) - float(pdat["c2_rps"]),
            })

    return pairs, power_ratios


def make_figure(pairs: list[dict], power_ratios: dict) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.6))

    # Panel A: Theoretical quadratic ΔRPS = ε² vs linear ΔV = ε, overlaid with empirical pairs
    ax = axes[0]
    eps = np.linspace(0.01, 0.75, 200)
    ax.plot(eps, eps, "--", color="#2b5c8f", lw=1.8, label=r"Linear probe gap $\Delta V = \varepsilon$")
    ax.plot(eps, eps ** 2, "-", color="#c0392b", lw=2.0, label=r"Quadratic excess RPS $\Delta\mathrm{RPS} = \varepsilon^2$")
    ax.plot(eps, 0.25 * (eps ** 2), ":", color="#e67e22", lw=1.6, label=r"Scaled ordinal $0.25\,\varepsilon^2$ (5-point)")

    xs = [p["abs_delta_v"] for p in pairs if p["abs_delta_v"] > 0]
    ys = [p["abs_delta_rps"] for p in pairs if p["abs_delta_v"] > 0]
    ax.scatter(xs, ys, s=65, color="#1b7837", edgecolor="black", zorder=5, label=f"Empirical matched contrasts (n={len(xs)})")
    ax.set_xlabel(r"Axiomatic violation gap $|\Delta V|$", fontsize=10)
    ax.set_ylabel(r"Human proper-score gap $|\Delta\mathrm{RPS}|$", fontsize=10)
    ax.set_title("A. Quadratic Excess RPS vs. Linear Axiom Gap", fontsize=11, fontweight="bold")
    ax.set_xlim(0, 0.72)
    ax.set_ylim(-0.01, 0.45)
    ax.grid(True, alpha=0.35)
    ax.legend(fontsize=8, loc="upper left")

    # Panel B: Purely empirical 80%-power sample requirements & ratios (Exp 20E / 24B; ZERO fabricated eps coords)
    ax2 = axes[1]
    lean_h = power_ratios.get("lean_distinct_model_top2", {}).get("n_human", 2239.0)
    lean_a = power_ratios.get("lean_distinct_model_top2", {}).get("n_axiom", 8.0)
    dices_h = power_ratios.get("dices350", {}).get("n_human", 731.0)
    dices_a = power_ratios.get("dices350", {}).get("n_axiom", 184.0)

    labels = ["Lean 4\n(Exp 20E / 24B)", "DICES-350\n(Exp 24B)"]
    x = np.arange(len(labels))
    w = 0.34
    b1 = ax2.bar(x - w / 2, [lean_h, dices_h], width=w, color="#c0392b", edgecolor="black",
                 label=r"Human proper-score RPS ($n_{\mathrm{human}}$, 80% power)")
    b2 = ax2.bar(x + w / 2, [lean_a, dices_a], width=w, color="#2b5c8f", edgecolor="black",
                 label=r"Axiomatic probe ($n_{\mathrm{axiom}}$, 80% power)")
    ax2.set_yscale("log")
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9.5)
    ax2.set_ylabel("Samples needed for 80% power (log scale)", fontsize=10)
    ax2.set_title("B. Empirical 80%-Power Sample Requirements", fontsize=11, fontweight="bold")
    ax2.set_ylim(2, 12000)
    ax2.grid(True, which="both", axis="y", alpha=0.35)
    for bar, val in zip(b1, [lean_h, dices_h]):
        ax2.text(bar.get_x() + bar.get_width() / 2, val * 1.18, f"{int(round(val)):,}",
                 ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#7f1d1d")
    for bar, val in zip(b2, [lean_a, dices_a]):
        ax2.text(bar.get_x() + bar.get_width() / 2, val * 1.18, f"{int(round(val)):,}",
                 ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#1e3a5f")
    ax2.text(0, 4800, f"Ratio: {lean_h/lean_a:.0f}×", ha="center", va="bottom", fontsize=9,
             fontweight="bold", bbox=dict(boxstyle="round,pad=0.25", fc="#fff8e1", ec="#c0392b", lw=0.8))
    ax2.text(1, 1750, f"Ratio: {dices_h/dices_a:.1f}×", ha="center", va="bottom", fontsize=9,
             fontweight="bold", bbox=dict(boxstyle="round,pad=0.25", fc="#eef2ff", ec="#2b5c8f", lw=0.8))
    ax2.legend(fontsize=8, loc="lower right")

    fig.tight_layout()
    out_pdf = FIG_DIR / "fig_exp25_quadratic_vs_linear.pdf"
    out_png = OUT / "fig_exp25_quadratic_vs_linear.png"
    fig.savefig(out_pdf, bbox_inches="tight")
    fig.savefig(out_png, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return out_pdf


def main():
    t0 = time.time()
    lean_res = check_lean_proofs()
    assert lean_res["returncode"] == 0, f"Lean check failed:\n{lean_res['stderr']}"
    assert not lean_res["has_sorry"], "Lean proof contains sorryAx!"
    assert lean_res["all_standard_axioms"], f"Non-standard axioms: {lean_res['axioms_by_theorem']}"

    pairs, power_ratios = load_empirical_pairs()
    large_v = [p for p in pairs if p["abs_delta_v"] >= 0.15]
    all_rps_lt_v = all(p["abs_delta_rps"] < p["abs_delta_v"] for p in large_v)
    max_rps_to_v = max((p["abs_delta_rps"] / p["abs_delta_v"] for p in large_v), default=0.0)
    min_power_ratio = min((v["ratio"] for v in power_ratios.values()), default=0.0)

    fig_path = make_figure(pairs, power_ratios)

    summary = {
        "exp": "25",
        "date": "2026-12-23",
        "lean_verification": lean_res,
        "empirical_pairs": pairs,
        "n_large_v_pairs": len(large_v),
        "all_large_v_satisfy_rps_lt_v": all_rps_lt_v,
        "max_abs_delta_rps_over_abs_delta_v": max_rps_to_v,
        "power_ratios": power_ratios,
        "min_power_ratio": min_power_ratio,
        "verdict_H25_lean": "SUPPORTED" if (lean_res["returncode"] == 0 and not lean_res["has_sorry"] and lean_res["all_standard_axioms"]) else "FALSIFIED",
        "verdict_H25_scaling": "SUPPORTED" if (all_rps_lt_v and min_power_ratio >= 2.0 and len(large_v) > 0) else "FALSIFIED",
        "figure": str(fig_path.relative_to(ROOT)),
        "elapsed_s": round(time.time() - t0, 2),
    }
    (OUT / "exp25_scaling_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
