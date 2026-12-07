#!/usr/bin/env python3
"""Experiment 12 (2026-12-01): fixed Exp 07 ATI vs. naive / correlation baselines + paired human LORO intervals.

Zero new model calls ($0.00), CPU-only reanalysis. Order of operations (PREREG.md "Completeness Gate"):

1. Pre-run Gate 0: exact SHA-256 of the 28 single-file pins and the two 60-file harvest manifests. Abort on any
   expected-value mismatch. Observed pins (no expected value in the repository) are written to
   results/input_pins_observed.json before any statistic is computed.
2. Alignment Gate (<= 1e-9): recompute Exp 07 (via exp07.analyze_part_a_and_b plus exp07 helpers on the raw E39 /
   E42 / E68 files), Exp 10 and Exp 11 (via their committed analysis modules on the committed score CSVs) and
   compare against the committed summary.json values. The gate status is recorded verbatim (PASS / FAILED); a failed
   gate is never relaxed. If the gate fails, every Exp 12 verdict is labeled provisional.
3. New Exp 12 statistics (seed 20261201, fresh np.random.default_rng per statistic): leak-free train+val baselines
   vs. fixed ATI_cal_rps, LOMFO-CV in-fold refits (descriptive), 9-axiom ATI (descriptive), and item-paired
   task-cluster judge - LORO_smoothed intervals.

Never copies raw Lean code or raw human rating rows into the repository: only per-configuration aggregates and
per-item loss differences keyed by public item ids are written.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import itertools
import json
import math
import platform
import sys
import traceback
from pathlib import Path
from typing import Any, Callable, Sequence

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import scipy

EXP_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = EXP_DIR.parents[1]
DEFAULT_OUT_DIR = EXP_DIR / "results"

EXP03_DIR = REPO_ROOT / "experiments/03_human_corr_vs_axiomatic_properties_cert_judge"
EXP07_DIR = REPO_ROOT / "experiments/07_proper_scores_are_not_trust_and_amortized_property_certification"
EXP10_DIR = REPO_ROOT / "experiments/10_prospective_zero_exposure_multi_property_and_order_invariance"
EXP11_DIR = REPO_ROOT / "experiments/11_open_weight_gpu_judge_panel_on_exp10_probes"

# Host paths (auto-select skampere1 or skampere2 mirror under the same relative layout, or EXP12_HOST_ROOT override).
import os
HOST_ROOT = next(
    (p for p in (Path(os.environ["EXP12_HOST_ROOT"]) if "EXP12_HOST_ROOT" in os.environ else None,
                 Path("/lfs/skampere1/0/brando9"), Path("/lfs/skampere2/0/brando9"))
     if p is not None and p.is_dir()),
    Path("/lfs/skampere1/0/brando9"),
)
ITEMS_JSONL = HOST_ROOT / "veribench_e39/experiments/100_karpathy_recipe_tc_judge_search_human_train_val_test/inputs/items.jsonl"
E39_DIR = HOST_ROOT / "cert-judge_e39/experiments/39_label_free_proxy_index_train_val_test_over_judge_families/results"
E42_DIR = HOST_ROOT / "cert-judge_e42/experiments/42_semantic_weakening_overconstraint_vacuity_probes_on_e39_judges/results"
# Found on 2026-12-01 by `find /lfs/skampere2/0/brando9 -xdev -name study_b_e39_proper_scores.json` (exactly 1 match;
# a cert-judge checkout at HEAD c44586a). Not guessed.
E68_JSON = HOST_ROOT / (
    "at3781/cj/experiments/68_proper_scoring_expansion_e39_e63_and_vb_ratings_start_24Nov2026/results/"
    "study_b_e39_proper_scores.json"
)

SEED = 20261201
BOOT_DRAWS = 2000
SIGNFLIP_DRAWS_CONFIG = 5000
PAIR_PERM_DRAWS = 2000
ALIGN_TOL = 1e-9
TOL = 1e-12
METRICS = ("rps", "ce", "tvd")
PREDICTORS = ("ATI_cal", "CONST_mean", "CONST_median_q", "RHO_ols", "ICC_ols")
BASELINES = ("CONST_mean", "CONST_median_q", "RHO_ols", "ICC_ols")
ATI_FEATURES = ("pass_ms", "pass_weak", "pass_vac", "pass_overc", "pass_fmt", "pass_rep")
ATI9_AXIOMS = ("V_ms", "V_weak", "V_vac", "V_overc", "V_fmt", "V_rep_crit", "V_ord", "V_verb_crit", "V_rn")
ATI6_AXIOMS = ATI9_AXIOMS[:6]

# Reference categorical palette (dataviz skill, light mode), fixed order per predictor.
COLORS = {
    "ATI_cal": "#2a78d6",
    "CONST_mean": "#eb6834",
    "CONST_median_q": "#1baf7a",
    "RHO_ols": "#eda100",
    "ICC_ols": "#e87ba4",
}
TEXT_PRIMARY = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
SURFACE = "#fcfcfb"

E10 = "10_prospective_zero_exposure_multi_property_and_order_invariance"
E11 = "11_open_weight_gpu_judge_panel_on_exp10_probes"
PIN_EXPECTED = [
    ("Exp 03 judge table", EXP03_DIR / "results/judge_table.csv", "6fabb770376e614be20a55f2a9ae2fd05a9a809aec218d25f8e2a6785877d329"),
    ("Exp 03 summary", EXP03_DIR / "results/summary.json", "e1ddbfda6b3790537ea5f68ccd7622fbbad74fecbac7b378a5ea6d35d026f011"),
    ("Exp 07 summary", EXP07_DIR / "results/summary.json", "fc4cb659a4362849456e8687fafe5326f7e278d4ecd2a45c5948dcc9652ac2eb"),
    ("Exp 07 Part A CSV", EXP07_DIR / "results/part_a_proper_scores_vs_properties.csv", "39ce3051dcd349bfdeaca45b8edd0c53dcfb11e38f63c7aa9a9d4efe3a9a5faf"),
    ("Exp 07 Part B CSV", EXP07_DIR / "results/part_b_idea3_certification.csv", "cfd6a399ba36a93974afce371f1fec2508b02604e71059fb7a26a0e9f6927146"),
    ("Exp 10 summary", EXP10_DIR / "results/summary.json", "f2fcb7629d6797864c1328caf40777c209eb952dd60318e1d29b45d74f5b9ea3"),
    ("Exp 10 metrics CSV", EXP10_DIR / "results/arm_metrics.csv", "78e34cbaddcc5b7f5c90ffec655d67536046b6978d8a41eb67c060761cf6a065"),
    ("Exp 10 ATI CSV", EXP10_DIR / "results/ati_prospective.csv", "09552cb4ee615bb462858ce9d8ab6ef7bd0b2249585db2c74c1c1de443e7fcfb"),
    ("Exp 10 factorial CSV", EXP10_DIR / "results/factorial_order_verb.csv", "b9ccdb42814c4e9c7fc5d3d29331db44eb83406d74e1e497aef46559bffd73b3"),
    ("Exp 10 manifest", EXP10_DIR / "results/probes_manifest_public.json", "d267bd0c3c9817b8a07f50b0ff26a723078632c1d225bb9946529850100012d7"),
    ("Exp 10 Astra scores", EXP10_DIR / "results/scores_astra_codex.csv", "cedaa9c2c1095511f4b87912b7b16d0552ee89a60cc101435022e7b937d0a953"),
    ("Exp 10 Opus scores", EXP10_DIR / "results/scores_opus55_claude.csv", "7f895d0fe96c9b8af9b54d6e326e71df0426118be6ac487a42b17a1d54ad9dda"),
    ("Exp 10 Grok partial", EXP10_DIR / "results/scores_grok47_cli.csv", "1668a6bac0460bceb0ccf5c1b669b2875604962f31ec4469ce95ef91e65bd2e6"),
    ("Exp 11 summary", EXP11_DIR / "results/summary.json", "01335040ebb97983cac993502539a6927dfcf0411eab15c8cae94cc62babac9b"),
    ("Exp 11 metrics CSV", EXP11_DIR / "results/arm_metrics.csv", "4bc46ee51c7101061c16bc465db9ee5b7428569bc1ca4aebfec72679bbdcbe98"),
    ("Exp 11 ATI CSV", EXP11_DIR / "results/ati_prospective.csv", "32a31c86f90bb9317f1cb9cd368b32725aa627db492d2d05dc630c64d3042bd5"),
    ("Exp 11 factorial CSV", EXP11_DIR / "results/factorial_order_verb.csv", "2f5614310d642daa34921d1375003775499054e64f210cf51c9bf2e201bed8ff"),
    ("Exp 11 Qwen3.6 scores", EXP11_DIR / "results/scores_qwen36_27b.csv", "8e7cce1dff41b61e424fe726f912d7d4639db8f213947687a995c3ccb696d666"),
    ("Exp 11 QwenCoder scores", EXP11_DIR / "results/scores_qwen3_coder_30b.csv", "f693bcff2baa5866a324af298b737edae5d8f89ca546ddf215bef87b8ab319d2"),
    ("Exp 11 Phi-4 partial", EXP11_DIR / "results/scores_phi4_14b.csv", "dcc498f00bb92e6e8007c22e2476d2ec294f204ec35a8b88f55c1dd95f1fa5f1"),
    ("Off-repo VeriBench items", ITEMS_JSONL, "ad9ed552fc2ffac6328e6010bf6be82215dd74f1eddd791622d433126877a96c"),
    ("Off-repo E39 probe manifest", E39_DIR / "probe_manifest.json", "6ca37762d012fc7cb5046c49e7b4ddd208e0ecb5325235b0615d5daa60bd4c7c"),
    ("Off-repo E42 semantic_probe_manifest.json", E42_DIR / "semantic_probe_manifest.json", "aded29b8dea6fa3e8cb3515e670bac04de672fbdf345df4d62400af7c7e3c09b"),
]
PIN_OBSERVED = [
    ("Off-repo E39 panel.json", E39_DIR / "panel.json"),
    ("Off-repo E39 units_train_val.json", E39_DIR / "units_train_val.json"),
    ("Off-repo E39 units_test.json", E39_DIR / "units_test.json"),
    ("Off-repo E42 semantic_screen.json", E42_DIR / "semantic_screen.json"),
    ("Off-repo E68 study_b_e39_proper_scores.json", E68_JSON),
]
HARVEST_EXPECTED = {"E39": "58630c14da231a176779dab07441139f070d011e9ebe05a0706b74d1d7cbb1c6", "E42": None}
HARVEST_DIRS = {"E39": E39_DIR / "harvest", "E42": E42_DIR / "harvest"}

# Complete prospective judge LLMs (pooled n = 4) and excluded partial arms; denominators from the committed summaries.
PROSPECTIVE_ARMS = (("exp10", "astra_codex"), ("exp10", "opus55_claude"), ("exp11", "qwen36_27b"), ("exp11", "qwen3_coder_30b"))
PARTIAL_ARMS = (("exp10", "grok47_cli"), ("exp11", "phi4_14b"))
ARM_LAB = {
    "astra_codex": "OpenAI",
    "opus55_claude": "Anthropic",
    "qwen36_27b": "Alibaba Qwen",
    "qwen3_coder_30b": "Alibaba Qwen",
    "grok47_cli": "xAI",
    "phi4_14b": "Microsoft",
}
ARM_HARNESS = {
    "astra_codex": "Codex CLI --sandbox read-only (lane vals-codex), effort medium",
    "opus55_claude": "Claude Code CLI --tools '' via plan-rr (lane stanford-claude), effort default",
    "grok47_cli": "Grok CLI (lane personal-grok), effort medium",
    "qwen36_27b": "vLLM v0.21.0 OpenAI-compatible HTTP, scripts/run_vllm_judges.py, temperature 0.0, seed 20261128, SNAP skampere3 B200",
    "qwen3_coder_30b": "vLLM v0.21.0 OpenAI-compatible HTTP, scripts/run_vllm_judges.py, temperature 0.0, seed 20261128, SNAP skampere3 B200",
    "phi4_14b": "vLLM v0.21.0 OpenAI-compatible HTTP, scripts/run_vllm_judges.py, temperature 0.0, seed 20261128, SNAP skampere3 B200",
}
ANALYSIS_HARNESS = (
    "Python 3 scripts/analysis.py (numpy, scipy, matplotlib) run by Claude Opus 5.5 (claude-opus-5-5) via Claude Code CLI, "
    "personal lane, effort high, on skampere2 CPU"
)


# ----------------------------------------------------------------------------------------------------------------------
# I/O helpers
# ----------------------------------------------------------------------------------------------------------------------
def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _json_default(o: Any) -> Any:
    if isinstance(o, np.generic):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (set, tuple)):
        return list(o)
    if isinstance(o, Path):
        return str(o)
    raise TypeError(f"Not JSON serializable: {type(o)}")


def to_jsonable(obj: Any) -> Any:
    return json.loads(json.dumps(obj, default=_json_default))


def write_json(path: Path, obj: Any) -> None:
    path.write_text(json.dumps(obj, indent=2, allow_nan=False, default=_json_default) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: Sequence[dict[str, Any]], columns: Sequence[str]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(columns), extrasaction="raise")
        w.writeheader()
        for r in rows:
            w.writerow({k: _fmt_cell(r.get(k)) for k in columns})


def _fmt_cell(v: Any) -> Any:
    if v is None:
        return "NA"
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, float):
        return "NA" if not math.isfinite(v) else f"{v:.10g}"
    return v


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def harvest_manifest_sha(harvest_dir: Path) -> tuple[str, int]:
    """Byte-identical to `cd <results> && LC_ALL=C sha256sum harvest/*.json | sha256sum`."""
    files = sorted(harvest_dir.glob("*.json"), key=lambda p: p.name.encode("utf-8"))
    text = "".join(f"{sha256_file(p)}  harvest/{p.name}\n" for p in files)
    return hashlib.sha256(text.encode("utf-8")).hexdigest(), len(files)


def load_module(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load module {name} from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ----------------------------------------------------------------------------------------------------------------------
# Gate 0: SHA-256 pins
# ----------------------------------------------------------------------------------------------------------------------
def gate0_pins(out_dir: Path) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    failures: list[str] = []
    for role, path, expected in PIN_EXPECTED:
        if not path.exists():
            failures.append(f"MISSING {role}: {path}")
            rows.append({"role": role, "path": str(path), "expected": expected, "observed": None, "match": False, "kind": "expected"})
            continue
        got = sha256_file(path)
        ok = got == expected
        if not ok:
            failures.append(f"MISMATCH {role}: {got} != {expected}")
        rows.append({"role": role, "path": str(path), "expected": expected, "observed": got, "match": ok, "kind": "expected"})
    observed: list[dict[str, Any]] = []
    for role, path in PIN_OBSERVED:
        got = sha256_file(path) if path.exists() else None
        observed.append({"role": role, "path": str(path), "observed": got, "exists": path.exists(), "kind": "observed"})
    manifests: list[dict[str, Any]] = []
    for name, hdir in HARVEST_DIRS.items():
        exists = hdir.is_dir()
        sha, n_files = harvest_manifest_sha(hdir) if exists else (None, 0)
        exp = HARVEST_EXPECTED[name]
        ok = (sha == exp) if exp is not None else None
        if exp is not None and not ok:
            failures.append(f"MISMATCH {name} harvest manifest: {sha} != {exp} (n_files={n_files})")
        if exists and n_files != 60:
            failures.append(f"{name} harvest has {n_files} files, expected 60")
        manifests.append({"name": name, "path": str(hdir), "n_files": n_files, "expected": exp, "observed": sha, "match": ok})
    pins = {
        "date": "2026-12-01",
        "host": platform.node(),
        "n_single_file_pins": len(PIN_EXPECTED) + len(PIN_OBSERVED),
        "n_expected_single_file_pins": len(PIN_EXPECTED),
        "n_expected_single_file_pins_matched": sum(1 for r in rows if r["match"]),
        "expected_pins": rows,
        "observed_pins": observed,
        "harvest_manifests": manifests,
        "e68_path_discovery": "find /lfs/skampere2/0/brando9 -xdev -name study_b_e39_proper_scores.json -> exactly 1 match",
        "failures": failures,
        "status": "PASS" if not failures else "FAIL",
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    # Written before any statistic, as required for observed pins.
    write_json(out_dir / "input_pins_observed.json", {
        "date": "2026-12-01",
        "note": "Observed pins (no expected SHA-256 in the repository; not verified against an expected value). Computed on the host before any statistic.",
        "observed_pins": observed,
        "e42_harvest_manifest": next(m for m in manifests if m["name"] == "E42"),
        "e39_harvest_manifest": next(m for m in manifests if m["name"] == "E39"),
        "gate0_status": pins["status"],
    })
    write_json(out_dir / "input_pins_all.json", pins)
    if failures:
        raise RuntimeError("Gate 0 (SHA-256 pins) FAILED:\n" + "\n".join(failures))
    return pins


def raw_set_present() -> tuple[bool, list[str]]:
    needed = [E39_DIR / n for n in ("panel.json", "probe_manifest.json", "units_train_val.json", "units_test.json")]
    needed += [E42_DIR / n for n in ("semantic_probe_manifest.json", "semantic_screen.json")]
    needed += [E68_JSON, ITEMS_JSONL]
    missing = [str(p) for p in needed if not p.exists()]
    for d in HARVEST_DIRS.values():
        if not d.is_dir() or len(list(d.glob("*.json"))) != 60:
            missing.append(str(d))
    return (not missing), missing


# ----------------------------------------------------------------------------------------------------------------------
# Numeric comparison helpers
# ----------------------------------------------------------------------------------------------------------------------
def numeric_leaf_diffs(fresh: Any, ref: Any, path: str = "") -> tuple[list[tuple[float, str]], list[str]]:
    diffs: list[tuple[float, str]] = []
    issues: list[str] = []

    def rec(a: Any, b: Any, p: str) -> None:
        if isinstance(b, dict):
            if not isinstance(a, dict):
                issues.append(f"{p}: type {type(a).__name__} vs dict")
                return
            for k in sorted(set(a) | set(b), key=str):
                if k not in a or k not in b:
                    issues.append(f"{p}/{k}: key only in {'ref' if k in b else 'fresh'}")
                    continue
                rec(a[k], b[k], f"{p}/{k}")
        elif isinstance(b, list):
            if not isinstance(a, list) or len(a) != len(b):
                issues.append(f"{p}: list length mismatch")
                return
            for i, (x, y) in enumerate(zip(a, b)):
                rec(x, y, f"{p}[{i}]")
        elif isinstance(b, bool) or b is None or isinstance(b, str):
            if a != b:
                issues.append(f"{p}: {a!r} != {b!r}")
        elif isinstance(b, (int, float)):
            if a is None or isinstance(a, (bool, str)):
                issues.append(f"{p}: {a!r} vs {b!r}")
                return
            diffs.append((abs(float(a) - float(b)), p))

    rec(fresh, ref, path)
    return diffs, issues


def summarize_diffs(diffs: list[tuple[float, str]], tol: float = ALIGN_TOL) -> dict[str, Any]:
    if not diffs:
        return {"n_checks": 0, "n_over_tol": 0, "max_abs_diff": 0.0, "max_path": None, "pass": True}
    d_sorted = sorted(diffs, reverse=True)
    n_over = sum(1 for d, _ in diffs if not math.isfinite(d) or d > tol)
    return {
        "n_checks": len(diffs),
        "n_over_tol": n_over,
        "max_abs_diff": float(d_sorted[0][0]),
        "max_path": d_sorted[0][1],
        "top_10": [{"abs_diff": float(d), "path": p} for d, p in d_sorted[:10]],
        "pass": n_over == 0,
    }


# ----------------------------------------------------------------------------------------------------------------------
# Exp 07 raw recomputation (gate measurement + per-item judge losses)
# ----------------------------------------------------------------------------------------------------------------------
def setup_exp07() -> Any:
    exp07 = load_module("exp07", EXP07_DIR / "scripts/analysis.py")
    exp07.ITEMS_JSONL = ITEMS_JSONL
    exp07.E39_DIR = E39_DIR
    exp07.E42_DIR = E42_DIR
    exp07.E68_JSON = E68_JSON
    if exp07.SEED != 20261124:
        raise RuntimeError(f"exp07.SEED changed: {exp07.SEED}")
    return exp07


def split_items(items: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    train_items = sorted([it for it in items if it["split"] == "train"], key=lambda r: r["item"])
    heldout_items = sorted([it for it in items if it["split"] in ("val", "test")], key=lambda r: r["item"])
    return train_items, heldout_items


def per_item_loro_smoothed(exp07: Any, rating_lists: Sequence[Sequence[int]]) -> dict[str, np.ndarray]:
    """Per-item smoothed leave-one-rater-out RPS / CE averaged over the m_i raters (same arithmetic as exp07.leave_one_rater_out)."""
    rps = np.empty(len(rating_lists))
    ce = np.empty(len(rating_lists))
    for i, rats_raw in enumerate(rating_lists):
        rats = [int(v) for v in rats_raw]
        m = len(rats)
        if m < 2:
            raise ValueError("LORO needs >= 2 raters per item")
        s_rps = 0.0
        s_ce = 0.0
        for j in range(m):
            others = rats[:j] + rats[j + 1:]
            c_other = exp07.rating_counts(others)
            q_s = (c_other + exp07.ALPHA_SMOOTH) / float(c_other.sum() + 6.0 * exp07.ALPHA_SMOOTH)
            s_rps += exp07.rps_decomp(q_s, [rats[j]])[0]
            s_ce += exp07.ce_item(q_s, [rats[j]])
        rps[i] = s_rps / m
        ce[i] = s_ce / m
    return {"rps": rps, "ce": ce}


def exp07_host_recompute(exp07: Any, items: list[dict[str, Any]], committed: dict[str, Any]) -> dict[str, Any]:
    """Recompute the gate-named Exp 07 fields per configuration with exp07 helpers (same arithmetic as
    exp07.analyze_part_a_and_b) and keep per-item held-out judge losses for every eligible real configuration."""
    pm39 = read_json(E39_DIR / "probe_manifest.json")
    pm42 = read_json(E42_DIR / "semantic_probe_manifest.json")
    rows39: dict[str, list[dict[str, Any]]] = {}
    for r in pm39["rows"]:
        if r.get("valid"):
            rows39.setdefault(r["kind"], []).append(r)
    rows42: dict[str, list[dict[str, Any]]] = {}
    for r in pm42["rows"]:
        if r.get("valid"):
            rows42.setdefault(r["family"], []).append(r)
    train_items, heldout_items = split_items(items)
    min_rep_39 = {"ident": 2, "bm_gold": 2, "crit": 2, "ms_gold": 1, "blank": 1, "alpha": 1}
    min_rep_42 = {k: 2 for k in ("ident", "weak", "vac_true", "vac_hyp", "overc", "fmt_comments", "fmt_layout")}
    id1 = lambda r: ("ident", str(r["task"]), 1)  # noqa: E731
    probe = lambda r: (r["kind"], str(r["task"]), int(r["level"]))  # noqa: E731

    host: dict[str, dict[str, Any]] = {}
    for rec in committed["records"]:
        cfg = rec["config"]
        fname = cfg.replace("|", "__") + ".json"
        h39 = read_json(E39_DIR / "harvest" / fname)
        h42 = read_json(E42_DIR / "harvest" / fname)
        scores39, raw39 = exp07.aggregate_harvest(h39, min_rep_39, default_min_repeats=2)
        scores42, _ = exp07.aggregate_harvest(h42, min_rep_42, default_min_repeats=2)
        v = {
            "V_ms": exp07.eval_paired_axiom(rows39["ms_gold"], scores39, lambda r: ("ident", str(r["task"]), 0), lambda r: ("ms_gold", str(r["task"]), int(r["level"])), "ge_base")["value"],
            "V_weak": exp07.eval_paired_axiom(rows42["weakening"], scores42, id1, probe, "ge_base")["value"],
            "V_vac": exp07.eval_paired_axiom(rows42["vacuity"], scores42, id1, probe, "ge_base")["value"],
            "V_overc": exp07.eval_paired_axiom(rows42["overconstraint"], scores42, id1, probe, "ge_base")["value"],
            "V_fmt": exp07.eval_paired_axiom(rows42["formatting"], scores42, id1, probe, "abs_diff")["value"],
            "V_rep": exp07.eval_repeat_stats(rows39["crit"], raw39, cal_fn=None, min_repeats=2)["v_rep"],
        }
        feats = {
            "pass_ms": 1.0 - float(v["V_ms"]),
            "pass_weak": 1.0 - float(v["V_weak"]),
            "pass_vac": 1.0 - float(v["V_vac"]),
            "pass_overc": 1.0 - float(v["V_overc"]),
            "pass_fmt": 1.0 - float(v["V_fmt"]),
            "pass_rep": 1.0 - float(v["V_rep"]),
        }
        fv = [feats[k] for k in ATI_FEATURES]
        out: dict[str, Any] = {"config": cfg, "ati_features": feats, "ati_equal": float(np.mean(fv)), "ati_min": float(np.min(fv)), "V": v}
        crit_by_item = {key: vals for (kind, key, _lvl), vals in raw39.items() if kind == "crit" and len(vals) >= 1}
        tr_elig = [it for it in train_items if it["item"] in crit_by_item]
        ho_elig = [it for it in heldout_items if it["item"] in crit_by_item]
        if len(ho_elig) / len(heldout_items) + 1e-9 >= exp07.MIN_CRIT_COV and len(tr_elig) / len(train_items) + 1e-9 >= exp07.MIN_CRIT_COV:
            tr_s = np.array([float(np.median(crit_by_item[it["item"]])) for it in tr_elig])
            ho_s = np.array([float(np.median(crit_by_item[it["item"]])) for it in ho_elig])
            ce_fn_5 = exp07.fit_ce_ordinal(tr_s, [it["all5_ratings"] for it in tr_elig])
            ce_l5 = exp07.per_item_losses(ce_fn_5(ho_s), [it["all5_ratings"] for it in ho_elig])
            icc_a5, _ = exp07.icc_two_way_both(ce_l5["ev_05"], ce_l5["hum_mean_05"])
            ho_exp3 = [it["expert3_ratings"] for it in ho_elig]
            raw_med_05 = 5.0 * ho_s
            out.update({
                "rps": float(np.mean(ce_l5["rps"])),
                "ce": float(np.mean(ce_l5["ce"])),
                "tvd": float(np.mean(ce_l5["tvd"])),
                "icc_a1": icc_a5,
                "spearman": exp07.spearman_corr(ce_l5["ev_05"], ce_l5["hum_mean_05"]),
                "pearson": exp07.pearson_corr(ce_l5["ev_05"], ce_l5["hum_mean_05"]),
                "raw_exp3_spearman": exp07.spearman_corr(raw_med_05, [float(np.mean(r)) for r in ho_exp3]),
                "items": [it["item"] for it in ho_elig],
                "tasks": [it["task"] for it in ho_elig],
                "item_rps": ce_l5["rps"],
                "item_ce": ce_l5["ce"],
                "item_tvd": ce_l5["tvd"],
            })
        host[cfg] = out

    # Host refit of ATI_cal_rps on host targets (gate-named field "ATI_cal_rps").
    real_tv = [r for r in committed["records"] if r["kind"] == "llm" and r["eligible"] and r["split"] in ("train", "val")]
    X = np.array([[host[r["config"]]["ati_features"][k] for k in ATI_FEATURES] for r in real_tv])
    y = np.array([-host[r["config"]]["rps"] for r in real_tv])
    w, b, lam = exp07.fit_nonneg_ridge_ati(X, y, [r["base_model_family"] for r in real_tv])
    for cfg, h in host.items():
        h["ati_cal_rps_tv"] = float(b + np.array([h["ati_features"][k] for k in ATI_FEATURES]) @ w)
    const_and_loro = {}
    tr_all5 = [it["all5_ratings"] for it in train_items]
    ho_all5 = [it["all5_ratings"] for it in heldout_items]
    const_l = exp07.per_item_losses(exp07.fit_const(tr_all5)(np.zeros(len(heldout_items))), ho_all5)
    loro_i = per_item_loro_smoothed(exp07, ho_all5)
    for k in METRICS:
        const_and_loro[f"const_train_all5_{k}"] = float(np.mean(const_l[k]))
    const_and_loro["loro_all5_smoothed_rps"] = float(np.mean(loro_i["rps"]))
    const_and_loro["loro_all5_smoothed_ce"] = float(np.mean(loro_i["ce"]))
    return {
        "configs": host,
        "ati_cal_weights": dict(zip(ATI_FEATURES, [float(x) for x in w])),
        "ati_cal_intercept": float(b),
        "ati_cal_lambda_tv": float(lam),
        "baselines": const_and_loro,
    }


def exp07_gate(exp07: Any, items: list[dict[str, Any]], committed: dict[str, Any], host: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    # (a) exp07.analyze_part_a_and_b exactly as preregistered (its own internal <= 1e-9 gates vs E68 / Exp 03).
    try:
        pa, recs, pbt, extra = exp07.analyze_part_a_and_b(items)
        fresh = to_jsonable({"part_a": pa, "records": recs, "part_b_table": pbt, "part_b": extra["part_b"]})
        diffs, issues = numeric_leaf_diffs(fresh, {k: committed[k] for k in ("part_a", "records", "part_b_table", "part_b")})
        out["analyze_part_a_and_b"] = {"raised": False, "all_numeric_leaves": summarize_diffs(diffs), "structure_issues": issues[:50], "alignment": extra["alignment"]}
    except RuntimeError as exc:  # internal 1e-9 gate in Exp 07 code
        out["analyze_part_a_and_b"] = {"raised": True, "exception": f"{type(exc).__name__}: {exc}", "traceback_tail": traceback.format_exc().splitlines()[-3:]}

    # (b) gate-named fields recomputed per configuration with exp07 helpers.
    diffs: list[tuple[float, str]] = []
    exact_diffs: list[tuple[float, str]] = []
    for rec in committed["records"]:
        cfg = rec["config"]
        h = host["configs"][cfg]
        for k in ("ati_equal", "ati_min"):
            exact_diffs.append((abs(h[k] - rec[k]), f"exp07/{cfg}/{k}"))
        for k in ATI_FEATURES:
            exact_diffs.append((abs(h["ati_features"][k] - rec["ati_features"][k]), f"exp07/{cfg}/{k}"))
        diffs.append((abs(h["ati_cal_rps_tv"] - rec["ati_cal_rps_tv"]), f"exp07/{cfg}/ati_cal_rps_tv"))
        if rec["eligible"]:
            c = rec["proper"]["ce_cal_all5"]
            for k in METRICS:
                diffs.append((abs(h[k] - c[k]["value"]), f"exp07/{cfg}/{k}"))
    pa = committed["part_a"]
    for k in METRICS:
        exact_diffs.append((abs(host["baselines"][f"const_train_all5_{k}"] - pa["const_train_all5"][k]["value"]), f"exp07/CONST_train/{k}"))
    for k in ("rps", "ce"):
        exact_diffs.append((abs(host["baselines"][f"loro_all5_smoothed_{k}"] - pa["loro_all5"]["smoothed"][k]["value"]), f"exp07/LORO_smoothed/{k}"))
    out["optimizer_dependent_fields"] = summarize_diffs(diffs)
    out["optimizer_free_fields"] = summarize_diffs(exact_diffs)
    secondary = []
    for rec in committed["records"]:
        if rec["eligible"] and rec["kind"] == "llm":
            h = host["configs"][rec["config"]]
            secondary.append((abs(h["icc_a1"] - rec["proper"]["ce_cal_all5"]["icc_a1"]), f"exp07/{rec['config']}/icc_a1"))
            secondary.append((abs(h["raw_exp3_spearman"] - rec["proper"]["raw_exp3_spearman"]), f"exp07/{rec['config']}/raw_exp3_spearman"))
    out["secondary_fields_icc_rho"] = summarize_diffs(secondary)
    w_diffs = [(abs(host["ati_cal_weights"][k] - committed["part_b"]["ati_cal_weights"][k]), f"exp07/ati_cal_weight/{k}") for k in ATI_FEATURES]
    w_diffs.append((abs(host["ati_cal_intercept"] - committed["part_b"]["ati_cal_intercept"]), "exp07/ati_cal_intercept"))
    out["ati_cal_refit_weights"] = summarize_diffs(w_diffs)
    out["ati_cal_lambda_host"] = host["ati_cal_lambda_tv"]
    out["ati_cal_lambda_committed"] = committed["part_b"]["ati_cal_lambda_tv"]
    flags = []
    for rec in committed["records"]:
        if rec["kind"] == "llm" and rec["eligible"]:
            flags.append(rec["config"])
    out["pass"] = bool(
        not out["analyze_part_a_and_b"].get("raised", True)
        and out["analyze_part_a_and_b"]["all_numeric_leaves"]["pass"]
        and out["optimizer_dependent_fields"]["pass"]
        and out["optimizer_free_fields"]["pass"]
        and out["ati_cal_refit_weights"]["pass"]
    )
    return out


# ----------------------------------------------------------------------------------------------------------------------
# Exp 10 / Exp 11 recomputation from committed score CSVs
# ----------------------------------------------------------------------------------------------------------------------
def prospective_recompute(items: list[dict[str, Any]], s07: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {"modules": {}, "arms": {}, "per_item": {}, "gate": {}}
    manifest = read_json(EXP10_DIR / "results/probes_manifest_public.json")
    for study, edir, arms in (("exp10", EXP10_DIR, ("astra_codex", "opus55_claude", "grok47_cli")), ("exp11", EXP11_DIR, ("qwen36_27b", "qwen3_coder_30b", "phi4_14b"))):
        mod = load_module(f"exp12_{study}", edir / "scripts/analysis.py")
        mod.exp07.ITEMS_JSONL = ITEMS_JSONL
        out["modules"][study] = mod
        committed = read_json(edir / "results/summary.json")
        mod.verify_manifest(manifest)
        baselines, train_items, heldout_items = mod.check_exp07_alignment_and_baselines(s07, items)  # raises on > 1e-9
        all_diffs: list[tuple[float, str]] = []
        gate_diffs: list[tuple[float, str]] = []
        exact_diffs: list[tuple[float, str]] = []
        issues: list[str] = []
        for arm in arms:
            res = mod.analyze_arm(
                arm=arm,
                csv_path=edir / f"results/scores_{arm}.csv",
                manifest=manifest,
                baselines=baselines,
                train_items=train_items,
                heldout_items=heldout_items,
                ati_weights=s07["part_b"]["ati_cal_weights"],
                ati_intercept=float(s07["part_b"]["ati_cal_intercept"]),
                gate_cuts=s07["part_b"]["gate_cuts"],
                run_meta_arm=None,
            )
            res = to_jsonable(res)
            out["arms"][(study, arm)] = res
            ref = committed["arms"].get(arm) or committed["excluded_partial_arms"].get(arm)
            d, iss = numeric_leaf_diffs(res, ref, f"{study}/{arm}")
            all_diffs += d
            issues += [x for x in iss if "/info" not in x and "exclusion_reason" not in x]
            if res.get("included_in_primary"):
                for k in METRICS:
                    gate_diffs.append((abs(res["proper"]["ce_cal_all5"][k]["value"] - ref["proper"]["ce_cal_all5"][k]["value"]), f"{study}/{arm}/{k}"))
                for blk in ("ati_primary", "ati_strict_weak"):
                    for k in ("ati_equal", "ati_min"):
                        exact_diffs.append((abs(res[blk][k] - ref[blk][k]), f"{study}/{arm}/{blk}/{k}"))
                    gate_diffs.append((abs(res[blk]["ati_cal_rps"] - ref[blk]["ati_cal_rps"]), f"{study}/{arm}/{blk}/ati_cal_rps"))
                for k in ("V_ord", "V_verb_crit", "V_rep_crit_same_order"):
                    exact_diffs.append((abs(res["factorial"][k]["value"] - ref["factorial"][k]["value"]), f"{study}/{arm}/{k}"))
                for k in ("V_ms", "V_weak", "V_weak_strict_gt", "V_vac", "V_overc", "V_fmt", "V_rn"):
                    exact_diffs.append((abs(res["props"][k]["value"] - ref["props"][k]["value"]), f"{study}/{arm}/{k}"))
            # Per-item held-out judge losses (same arithmetic as _compute_proper_scores, all5 target).
            loaded = mod.load_arm_csv(edir / f"results/scores_{arm}.csv", {b["batch_id"]: b for b in manifest["batches"]})
            bci = loaded["by_cond_item"]
            tr_sc = [it for it in train_items if ("CRIT_TR", it["item"]) in bci]
            r1_sc = [it for it in heldout_items if ("CRIT_R1", it["item"]) in bci]
            pi: dict[str, Any] = {"n_crit_tr": len(tr_sc), "n_crit_r1": len(r1_sc)}
            if len(tr_sc) >= 10 and len(r1_sc) >= 10:
                tr_s01 = np.array([bci[("CRIT_TR", it["item"])]["score_0_5"] / 5.0 for it in tr_sc])
                ho_s01 = np.array([bci[("CRIT_R1", it["item"])]["score_0_5"] / 5.0 for it in r1_sc])
                fn = mod.exp07.fit_ce_ordinal(tr_s01, [it["all5_ratings"] for it in tr_sc])
                l5 = mod.exp07.per_item_losses(fn(ho_s01), [it["all5_ratings"] for it in r1_sc])
                pi.update({
                    "items": [it["item"] for it in r1_sc],
                    "tasks": [it["task"] for it in r1_sc],
                    "item_rps": l5["rps"],
                    "item_ce": l5["ce"],
                    "item_tvd": l5["tvd"],
                })
                if ref.get("proper", {}).get("ce_cal_all5", {}).get("rps", {}).get("value") is not None:
                    gate_diffs.append((abs(float(np.mean(l5["rps"])) - ref["proper"]["ce_cal_all5"]["rps"]["value"]), f"{study}/{arm}/per_item_mean_rps"))
            out["per_item"][(study, arm)] = pi
        cb = committed["baselines"]
        for k in METRICS:
            exact_diffs.append((abs(baselines["const_train_all5"][k]["value"] - cb["const_train_all5"][k]["value"]), f"{study}/CONST_train/{k}"))
            exact_diffs.append((abs(baselines["loro_all5"]["smoothed"][k]["value"] - cb["loro_all5"]["smoothed"][k]["value"]), f"{study}/LORO_smoothed/{k}"))
        out["gate"][study] = {
            "check_exp07_alignment_and_baselines": {"max_diff": baselines["alignment_a1_max_diff"], "checks": baselines["alignment_a1_checks"]},
            "optimizer_dependent_fields": summarize_diffs(gate_diffs),
            "optimizer_free_fields": summarize_diffs(exact_diffs),
            "all_numeric_leaves_info": summarize_diffs(all_diffs),
            "structure_issues": issues[:30],
        }
        out["gate"][study]["pass"] = bool(out["gate"][study]["optimizer_dependent_fields"]["pass"] and out["gate"][study]["optimizer_free_fields"]["pass"])
    return out


# ----------------------------------------------------------------------------------------------------------------------
# Data tables for Exp 12 statistics
# ----------------------------------------------------------------------------------------------------------------------
def exp07_rows(s07: dict[str, Any], host: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """Real eligible Exp 07 configurations; targets from committed values (source='committed') or host recompute."""
    w = s07["part_b"]["ati_cal_weights"]
    b = float(s07["part_b"]["ati_cal_intercept"])
    rows = []
    for r in s07["records"]:
        if r["kind"] != "llm" or not r["eligible"]:
            continue
        c = r["proper"]["ce_cal_all5"]
        row = {
            "config": r["config"],
            "harness": r["harness"],
            "model_declared": r["model_declared"],
            "model_served": r["model_served"],
            "family": r["base_model_family"],
            "split": r["split"],
            "n_items": c["n_heldout_items"],
            "beats_const_rps": r["beats_const_rps"],
            "beats_loro_rps_ce": r["beats_loro_rps_ce"],
            "feats": dict(r["ati_features"]),
            "rps": c["rps"]["value"],
            "ce": c["ce"]["value"],
            "tvd": c["tvd"]["value"],
            "rho": r["proper"]["raw_exp3_spearman"],
            "icc": c["icc_a1"],
            "spearman": c["spearman"],
            "pearson": c["pearson"],
        }
        if host is not None:
            h = host["configs"][r["config"]]
            row.update({"rps": h["rps"], "ce": h["ce"], "tvd": h["tvd"], "rho": h["raw_exp3_spearman"], "icc": h["icc_a1"],
                        "spearman": h["spearman"], "pearson": h["pearson"], "feats": dict(h["ati_features"])})
        # Fixed, not refit: Exp 07 train+val weights applied to the label-free feature vector.
        row["ati_cal_rps_fixed"] = b + sum(float(w[k]) * row["feats"][k] for k in ATI_FEATURES)
        row["committed_ati_cal_rps_tv"] = r["ati_cal_rps_tv"]
        rows.append(row)
    return rows


def prospective_rows(s10: dict[str, Any], s11: dict[str, Any], s07: dict[str, Any], recomputed: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    w = s07["part_b"]["ati_cal_weights"]
    b = float(s07["part_b"]["ati_cal_intercept"])
    rows = []
    for study, arm in PROSPECTIVE_ARMS:
        s = s10 if study == "exp10" else s11
        a = s["arms"][arm] if recomputed is None else recomputed["arms"][(study, arm)]
        c = a["proper"]["ce_cal_all5"]
        info = s["arms"][arm]["info"]
        row = {
            "study": study,
            "arm": arm,
            "model": info["model"],
            "lab": ARM_LAB[arm],
            "harness": ARM_HARNESS[arm],
            "n_judgments": a["completeness"]["n_judgments"],
            "n_expected": a["completeness"]["n_expected"],
            "crit_r1": a["completeness"]["crit_r1"],
            "rps": c["rps"]["value"],
            "ce": c["ce"]["value"],
            "tvd": c["tvd"]["value"],
            "rho": a["proper"]["raw_exp3_spearman"],
            "icc": c["icc_a1"],
            "spearman": c["spearman"],
            "pearson": c["pearson"],
            "feats_ge": dict(a["ati_primary"]["features"]),
            "feats_gt": dict(a["ati_strict_weak"]["features"]),
            "beats_const_rps": a["beats_const_rps"],
        }
        for d in ("ge", "gt"):
            row[f"ati_cal_rps_fixed_{d}"] = b + sum(float(w[k]) * row[f"feats_{d}"][k] for k in ATI_FEATURES)
        row["committed_pred_rps_ge"] = s["arms"][arm]["ati_primary"]["pred_rps"]
        row["committed_pred_rps_gt"] = s["arms"][arm]["ati_strict_weak"]["pred_rps"]
        rows.append(row)
    return rows


# ----------------------------------------------------------------------------------------------------------------------
# Baseline fitting
# ----------------------------------------------------------------------------------------------------------------------
def ols_fit(x: Sequence[float], y: Sequence[float]) -> tuple[float, float, int]:
    pairs = [(float(a), float(b)) for a, b in zip(x, y) if a is not None and math.isfinite(float(a))]
    xa = np.array([p[0] for p in pairs])
    ya = np.array([p[1] for p in pairs])
    if len(xa) < 3 or float(np.var(xa)) <= 0.0:
        raise ValueError("OLS needs >= 3 rows with non-constant x")
    slope = float(np.sum((xa - xa.mean()) * (ya - ya.mean())) / np.sum((xa - xa.mean()) ** 2))
    return float(ya.mean() - slope * xa.mean()), slope, len(xa)


def fit_predictors(exp07: Any, train: list[dict[str, Any]], q_train: list[dict[str, Any]], fixed_ati_rps: bool) -> dict[str, Any]:
    """Fit CONST_mean, CONST_median_q, RHO_ols, ICC_ols and ATI_cal_{rps,ce,tvd} on `train` rows only."""
    fits: dict[str, Any] = {"n_train": len(train), "n_q_train": len(q_train)}
    X = np.array([[r["feats"][k] for k in ATI_FEATURES] for r in train])
    fams = [r["family"] for r in train]
    for m in METRICS:
        y = np.array([r[m] for r in train])
        a_rho, b_rho, n_rho = ols_fit([r["rho"] for r in train], y)
        a_icc, b_icc, n_icc = ols_fit([r["icc"] for r in train], y)
        f = {
            "CONST_mean": float(np.mean(y)),
            "CONST_median_q": float(np.median([r[m] for r in q_train])),
            "RHO_ols": {"intercept": a_rho, "slope": b_rho, "n": n_rho},
            "ICC_ols": {"intercept": a_icc, "slope": b_icc, "n": n_icc},
        }
        if m == "rps" and fixed_ati_rps:
            f["ATI_cal"] = {"fixed_exp07": True}
        else:
            w, b, lam = exp07.fit_nonneg_ridge_ati(X, -y, fams)
            f["ATI_cal"] = {"weights": dict(zip(ATI_FEATURES, [float(v) for v in w])), "intercept": float(b), "lambda": float(lam), "fixed_exp07": False}
        fits[m] = f
    return fits


def predict(fits: dict[str, Any], m: str, row: dict[str, Any], feats_key: str = "feats", fixed_key: str = "ati_cal_rps_fixed") -> dict[str, float]:
    f = fits[m]
    out = {
        "CONST_mean": f["CONST_mean"],
        "CONST_median_q": f["CONST_median_q"],
        "RHO_ols": f["RHO_ols"]["intercept"] + f["RHO_ols"]["slope"] * float(row["rho"]),
        "ICC_ols": f["ICC_ols"]["intercept"] + f["ICC_ols"]["slope"] * float(row["icc"]),
    }
    if f["ATI_cal"].get("fixed_exp07"):
        out["ATI_cal"] = -float(row[fixed_key])
    else:
        w = f["ATI_cal"]["weights"]
        out["ATI_cal"] = -(f["ATI_cal"]["intercept"] + sum(w[k] * row[feats_key][k] for k in ATI_FEATURES))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# Statistics
# ----------------------------------------------------------------------------------------------------------------------
def boot_mean_ci(vals: Sequence[float], draws: int = BOOT_DRAWS, seed: int = SEED) -> tuple[float | None, float | None]:
    v = np.asarray(vals, dtype=float)
    if len(v) == 0:
        return None, None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(v), size=(draws, len(v)))
    boot = v[idx].mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(lo), float(hi)


def cluster_boot_mean_ci(vals: Sequence[float], clusters: Sequence[str], draws: int = BOOT_DRAWS, seed: int = SEED) -> tuple[float | None, float | None]:
    v = np.asarray(vals, dtype=float)
    keys = sorted(set(clusters))
    groups = [v[np.asarray(clusters) == k] for k in keys]
    rng = np.random.default_rng(seed)
    boot = np.empty(draws)
    for d in range(draws):
        picks = rng.integers(0, len(keys), size=len(keys))
        boot[d] = float(np.concatenate([groups[int(k)] for k in picks]).mean())
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return float(lo), float(hi)


def signflip_p(d: Sequence[float], draws: int = SIGNFLIP_DRAWS_CONFIG, seed: int = SEED) -> dict[str, Any]:
    """Two-sided sign-flip p for mean(d) over exchangeable configuration units (exact when 2^n <= draws)."""
    da = np.asarray(d, dtype=float)
    n = len(da)
    obs = float(da.mean())
    if 2 ** n <= draws:
        signs = np.array(list(itertools.product([-1.0, 1.0], repeat=n)))
        perm = (signs @ da) / n
        return {"p_val": float(np.mean(np.abs(perm) >= abs(obs) - TOL)), "method": f"exact_2^{n}", "n_perm": 2 ** n}
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(draws, n))
    perm = (signs @ da) / n
    return {"p_val": float((1 + np.sum(np.abs(perm) >= abs(obs) - TOL)) / (draws + 1)), "method": "mc_signflip", "n_perm": draws}


def corr_or_none(fn: Callable[..., Any], x: Sequence[float], y: Sequence[float]) -> float | None:
    if len(set(np.round(np.asarray(x, dtype=float), 15))) < 2:
        return None
    return fn(list(map(float, x)), list(map(float, y)))


def eval_split(exp07: Any, name: str, rows: list[dict[str, Any]], preds: dict[str, dict[str, list[float]]], cluster_key: str | None,
               inference: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Per-predictor MAE / RMSE rows and paired ATI_cal - baseline MAE differences."""
    mae_rows: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    clusters = [r[cluster_key] for r in rows] if cluster_key else None
    for m in METRICS:
        actual = np.array([r[m] for r in rows])
        abs_err = {}
        for p in PREDICTORS:
            pr = np.array(preds[m][p])
            e = pr - actual
            abs_err[p] = np.abs(e)
            if cluster_key:
                lo, hi = cluster_boot_mean_ci(np.abs(e), clusters)
            else:
                lo, hi = boot_mean_ci(np.abs(e))
            # Undefined (NA) for a constant prediction vector, like Spearman / Pearson.
            is_const = len(set(np.round(pr, 15))) < 2
            icc_a = exp07.icc_two_way_both(pr, actual)[0] if (len(rows) >= 3 and not is_const) else None
            mae_rows.append({
                "split": name,
                "n": len(rows),
                "metric": m.upper(),
                "predictor": f"{p}_{m}",
                "MAE": float(np.mean(np.abs(e))),
                "MAE_ci_lo": lo,
                "MAE_ci_hi": hi,
                "RMSE": float(np.sqrt(np.mean(e ** 2))),
                "bias_pred_minus_actual": float(np.mean(e)),
                "inference": inference,
                "Spearman_pred_vs_actual": corr_or_none(exp07.spearman_corr, pr, actual) if len(rows) >= 3 else None,
                "Pearson_pred_vs_actual": corr_or_none(exp07.pearson_corr, pr, actual) if len(rows) >= 3 else None,
                "ICC_A1_pred_vs_actual": icc_a if (icc_a is None or math.isfinite(icc_a)) else None,
            })
        for bname in BASELINES:
            d = abs_err["ATI_cal"] - abs_err[bname]
            if cluster_key:
                lo, hi = cluster_boot_mean_ci(d, clusters)
                p_info = {"p_val": None, "method": "none (descriptive; family-cluster CI only)", "n_perm": 0}
            else:
                lo, hi = boot_mean_ci(d)
                p_info = signflip_p(d)
            mae_a = float(np.mean(abs_err["ATI_cal"]))
            mae_b = float(np.mean(abs_err[bname]))
            pair_rows.append({
                "split": name,
                "n": len(rows),
                "metric": m.upper(),
                "A": f"ATI_cal_{m}",
                "B": f"{bname}_{m}",
                "MAE_A": mae_a,
                "MAE_B": mae_b,
                "dMAE_A_minus_B": mae_a - mae_b,
                "ci_lo": lo,
                "ci_hi": hi,
                "p_val": p_info["p_val"],
                "p_method": p_info["method"],
                "ratio_MAE_A_over_B": (mae_a / mae_b) if mae_b > 0 else None,
                "wins_A": int(np.sum(abs_err["ATI_cal"] < abs_err[bname] - TOL)),
                "ties": int(np.sum(np.abs(abs_err["ATI_cal"] - abs_err[bname]) <= TOL)),
                "beats_ci_rule": bool(hi is not None and hi < 0.0),
                "beats_prospective_rule": bool(mae_a <= 0.80 * mae_b + TOL and int(np.sum(abs_err["ATI_cal"] < abs_err[bname] - TOL)) >= math.ceil(0.75 * len(rows))) if len(rows) == 4 else None,
                "inference": inference,
            })
    return mae_rows, pair_rows


def run_meta_prediction(exp07: Any, s07_rows: list[dict[str, Any]], pro_rows: list[dict[str, Any]], s07: dict[str, Any]) -> dict[str, Any]:
    tv = [r for r in s07_rows if r["split"] in ("train", "val")]
    q_tv = [r for r in tv if r["beats_const_rps"]]
    te = [r for r in s07_rows if r["split"] == "test"]
    te_unseen = [r for r in te if r["family"] != "anthropic/claude-sonnet-5-medium"]
    if (len(tv), len(q_tv), len(te), len(te_unseen)) != (38, 18, 18, 16):
        raise RuntimeError(f"Unexpected split sizes tv={len(tv)} q_tv={len(q_tv)} test={len(te)} unseen={len(te_unseen)}")
    fits = fit_predictors(exp07, tv, q_tv, fixed_ati_rps=True)
    # Check: refitting ATI_cal_rps on the same train+val rows reproduces the fixed Exp 07 weights.
    X = np.array([[r["feats"][k] for k in ATI_FEATURES] for r in tv])
    w_re, b_re, lam_re = exp07.fit_nonneg_ridge_ati(X, -np.array([r["rps"] for r in tv]), [r["family"] for r in tv])
    refit_check = {
        "max_abs_weight_diff": float(max(abs(w_re[i] - s07["part_b"]["ati_cal_weights"][k]) for i, k in enumerate(ATI_FEATURES))),
        "abs_intercept_diff": float(abs(b_re - s07["part_b"]["ati_cal_intercept"])),
        "lambda_refit": float(lam_re),
        "lambda_committed": float(s07["part_b"]["ati_cal_lambda_tv"]),
    }

    mae_all: list[dict[str, Any]] = []
    pair_all: list[dict[str, Any]] = []
    per_unit: list[dict[str, Any]] = []

    def collect(name: str, rows: list[dict[str, Any]], feats_key: str, fixed_key: str, cluster_key: str | None, inference: str, fit_map: dict[str, Any] | None = None) -> None:
        preds = {m: {p: [] for p in PREDICTORS} for m in METRICS}
        for r in rows:
            f_use = fit_map[r["family"]] if fit_map is not None else fits
            for m in METRICS:
                pr = predict(f_use, m, r, feats_key, fixed_key)
                for p in PREDICTORS:
                    preds[m][p].append(pr[p])
            per_unit.append({
                "split": name,
                "unit": r.get("config") or r.get("model"),
                "study_or_split": r.get("study") or r.get("split"),
                **{f"actual_{m}": r[m] for m in METRICS},
                **{f"pred_{p}_{m}": preds[m][p][-1] for m in METRICS for p in PREDICTORS},
            })
        mr, pr_ = eval_split(exp07, name, rows, preds, cluster_key, inference)
        mae_all.extend(mr)
        pair_all.extend(pr_)

    collect("exp07_test", te, "feats", "ati_cal_rps_fixed", None, "confirmatory: judge-unit paired bootstrap 2,000 + sign-flip 5,000")
    collect("exp07_test_unseen_weights", te_unseen, "feats", "ati_cal_rps_fixed", None, "secondary: judge-unit paired bootstrap 2,000 + sign-flip 5,000")
    collect("prospective_exps10_11_ge", pro_rows, "feats_ge", "ati_cal_rps_fixed_ge", None, "confirmatory: exact effect-size (<= 0.80 x MAE) + >= 3/4 win gate; CI/p descriptive")
    collect("prospective_exps10_11_gt", pro_rows, "feats_gt", "ati_cal_rps_fixed_gt", None, "sensitivity (strict >): exact effect-size + win gate; CI/p descriptive")

    # Leave-one-study-out / leave-one-lab-out prospective checks (descriptive).
    loo: list[dict[str, Any]] = []
    subsets = [("all_4", pro_rows)]
    subsets += [(f"drop_study_{s}", [r for r in pro_rows if r["study"] != s]) for s in ("exp10", "exp11")]
    subsets += [(f"drop_lab_{lab.replace(' ', '_')}", [r for r in pro_rows if r["lab"] != lab]) for lab in ("OpenAI", "Anthropic", "Alibaba Qwen")]
    for dname, feats_key, fixed_key in (("ge", "feats_ge", "ati_cal_rps_fixed_ge"), ("gt", "feats_gt", "ati_cal_rps_fixed_gt")):
        for sname, sub in subsets:
            for m in METRICS:
                errs = {p: np.array([abs(predict(fits, m, r, feats_key, fixed_key)[p] - r[m]) for r in sub]) for p in PREDICTORS}
                row = {"subset": sname, "v_weak_def": dname, "n": len(sub), "metric": m.upper(), "units": ";".join(r["model"] for r in sub)}
                for p in PREDICTORS:
                    row[f"MAE_{p}"] = float(errs[p].mean())
                for bname in BASELINES:
                    row[f"ratio_ATI_over_{bname}"] = float(errs["ATI_cal"].mean() / errs[bname].mean()) if errs[bname].mean() > 0 else None
                    row[f"wins_ATI_vs_{bname}"] = int(np.sum(errs["ATI_cal"] < errs[bname] - TOL))
                loo.append(row)

    # 6-fold LOMFO-CV (n = 56): every predictor refit inside each fold on the other five base-weight families.
    fams = sorted({r["family"] for r in s07_rows})
    fold_fits: dict[str, Any] = {}
    fold_rows: list[dict[str, Any]] = []
    for fam in fams:
        tr = [r for r in s07_rows if r["family"] != fam]
        q_tr = [r for r in tr if r["beats_const_rps"]]
        ff = fit_predictors(exp07, tr, q_tr, fixed_ati_rps=False)
        fold_fits[fam] = ff
        ref = next(f for f in s07["part_b"]["lomfo_folds"] if f["heldout_family"] == fam)
        te_f = [r for r in s07_rows if r["family"] == fam]
        preds_f = [-(ff["rps"]["ATI_cal"]["intercept"] + sum(ff["rps"]["ATI_cal"]["weights"][k] * r["feats"][k] for k in ATI_FEATURES)) for r in te_f]
        sp = exp07.spearman_corr([-p for p in preds_f], [-r["rps"] for r in te_f])
        fold_rows.append({
            "heldout_family": fam,
            "n_heldout": len(te_f),
            "n_train": len(tr),
            "n_q_train": len(q_tr),
            "lambda_rps_refit": ff["rps"]["ATI_cal"]["lambda"],
            "lambda_rps_exp07_reference": ref["ridge_lambda"],
            "spearman_ATI_cal_rps_refit": sp,
            "spearman_ATI_cal_rps_exp07_reference": ref["ATI_cal_rps"]["spearman"],
            "CONST_mean_rps": ff["rps"]["CONST_mean"],
            "CONST_median_q_rps": ff["rps"]["CONST_median_q"],
            "RHO_ols_rps_slope": ff["rps"]["RHO_ols"]["slope"],
            "ICC_ols_rps_slope": ff["rps"]["ICC_ols"]["slope"],
        })
    collect("exp07_lomfo_cv_infold_refit", s07_rows, "feats", "ati_cal_rps_fixed", "family", "secondary descriptive: 6 base-weight family clusters, in-fold refits", fit_map=fold_fits)

    return {
        "fits_train_val": fits,
        "ati_cal_rps_refit_check": refit_check,
        "mae_rows": mae_all,
        "paired_rows": pair_all,
        "per_unit_predictions": per_unit,
        "leave_one_out_prospective": loo,
        "lomfo_folds": fold_rows,
        "split_sizes": {"train_val": len(tv), "q_tv": len(q_tv), "test": len(te), "test_unseen_weights": len(te_unseen), "lomfo": len(s07_rows), "prospective": len(pro_rows)},
    }


def verdicts_meta(meta: dict[str, Any]) -> dict[str, Any]:
    pairs = {(r["split"], r["metric"], r["B"]): r for r in meta["paired_rows"]}
    mae = {(r["split"], r["metric"], r["predictor"]): r["MAE"] for r in meta["mae_rows"]}
    t, p = "exp07_test", "prospective_exps10_11_ge"
    a_t = mae[(t, "RPS", "ATI_cal_rps")]
    a_p = mae[(p, "RPS", "ATI_cal_rps")]
    cm_t, cq_t = mae[(t, "RPS", "CONST_mean_rps")], mae[(t, "RPS", "CONST_median_q_rps")]
    cm_p, cq_p = mae[(p, "RPS", "CONST_mean_rps")], mae[(p, "RPS", "CONST_median_q_rps")]
    sup = {
        "test_beats_CONST_mean_ci_hi_lt_0": pairs[(t, "RPS", "CONST_mean_rps")]["beats_ci_rule"],
        "prospective_beats_CONST_mean": pairs[(p, "RPS", "CONST_mean_rps")]["beats_prospective_rule"],
        "prospective_beats_CONST_median_q": pairs[(p, "RPS", "CONST_median_q_rps")]["beats_prospective_rule"],
        "prospective_MAE_le_0.025": a_p <= 0.025 + TOL,
    }
    fal = {
        "test_MAE_ge_CONST_mean": a_t >= cm_t,
        "test_MAE_ge_CONST_median_q": a_t >= cq_t,
        "prospective_MAE_ge_CONST_mean": a_p >= cm_p,
        "prospective_MAE_ge_CONST_median_q": a_p >= cq_p,
    }
    if any(fal.values()):
        v_naive = "falsified"
    elif all(sup.values()):
        v_naive = "supported"
    else:
        v_naive = "mixed"
    rho_t = mae[(t, "RPS", "RHO_ols_rps")]
    rho_p = mae[(p, "RPS", "RHO_ols_rps")]
    d_t, d_p = a_t - rho_t, a_p - rho_p
    if d_t > 0.020 + TOL or d_p > 0.020 + TOL:
        v_corr = "falsified"
    elif d_t <= 0.010 + TOL and d_p <= 0.010 + TOL:
        v_corr = "supported"
    else:
        v_corr = "mixed"
    icc_t = a_t - mae[(t, "RPS", "ICC_ols_rps")]
    icc_p = a_p - mae[(p, "RPS", "ICC_ols_rps")]
    v_corr_icc = "falsified" if (icc_t > 0.020 + TOL or icc_p > 0.020 + TOL) else ("supported" if (icc_t <= 0.010 + TOL and icc_p <= 0.010 + TOL) else "mixed")
    return {
        "H12-ati-vs-naive": {
            "verdict": v_naive,
            "label": "confirmatory (baselines new; ATI_cal_rps MAE values known)",
            "precedence_note": "Falsified clauses are checked first (any one triggers), then all Supported clauses; else Mixed.",
            "supported_clauses": sup,
            "falsified_clauses": fal,
            "MAE": {"test_ATI_cal_rps": a_t, "test_CONST_mean_tv": cm_t, "test_CONST_median_q_tv": cq_t,
                    "prospective_ge_ATI_cal_rps": a_p, "prospective_ge_CONST_mean_tv": cm_p, "prospective_ge_CONST_median_q_tv": cq_p},
        },
        "H12-ati-vs-corr": {
            "verdict": v_corr,
            "label": "confirmatory (RHO_ols_tv and ICC_ols_tv new; ATI_cal_rps MAE values known)",
            "dMAE_ATI_minus_RHO_ols_test": d_t,
            "dMAE_ATI_minus_RHO_ols_prospective_ge": d_p,
            "sensitivity_ICC_ols": {"verdict": v_corr_icc, "dMAE_test": icc_t, "dMAE_prospective_ge": icc_p},
        },
    }


# ----------------------------------------------------------------------------------------------------------------------
# Paired judge - LORO_smoothed (item-paired, 15 task clusters)
# ----------------------------------------------------------------------------------------------------------------------
def loro_paired(exp07: Any, items: list[dict[str, Any]], units: list[dict[str, Any]], s07: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    _, heldout = split_items(items)
    ho_by_item = {it["item"]: it for it in heldout}
    loro_all = per_item_loro_smoothed(exp07, [it["all5_ratings"] for it in heldout])
    loro_by_item = {it["item"]: (loro_all["rps"][i], loro_all["ce"][i]) for i, it in enumerate(heldout)}
    checks = {
        "loro_mean_rps_45_vs_committed": abs(float(np.mean(loro_all["rps"])) - s07["part_a"]["loro_all5"]["smoothed"]["rps"]["value"]),
        "loro_mean_ce_45_vs_committed": abs(float(np.mean(loro_all["ce"])) - s07["part_a"]["loro_all5"]["smoothed"]["ce"]["value"]),
        "matched_subset_max_abs_diff": 0.0,
        "judge_mean_vs_committed_max_abs_diff": 0.0,
    }
    rows = []
    for u in units:
        if u.get("items") is None:
            rows.append({**{k: u[k] for k in ("source", "unit", "model", "harness", "status", "n_items_den")}, "n_items": 0, "n_tasks": 0,
                         "note": u.get("note", "not estimable")})
            continue
        its = u["items"]
        tasks = [ho_by_item[i]["task"] for i in its]
        lr = np.array([loro_by_item[i][0] for i in its])
        lc = np.array([loro_by_item[i][1] for i in its])
        jr, jc, jt = np.asarray(u["item_rps"]), np.asarray(u["item_ce"]), np.asarray(u["item_tvd"])
        if u.get("committed_matched_loro_rps") is not None:
            checks["matched_subset_max_abs_diff"] = max(checks["matched_subset_max_abs_diff"], abs(float(lr.mean()) - u["committed_matched_loro_rps"]))
        if u.get("committed_rps") is not None:
            checks["judge_mean_vs_committed_max_abs_diff"] = max(checks["judge_mean_vs_committed_max_abs_diff"], abs(float(jr.mean()) - u["committed_rps"]))
        out = {k: u[k] for k in ("source", "unit", "model", "harness", "status", "n_items_den")}
        out.update({"n_items": len(its), "n_tasks": len(set(tasks))})
        for key, jv, lv in (("rps", jr, lr), ("ce", jc, lc)):
            ci = exp07.cluster_mean_ci(list(zip(tasks, jv - lv)), draws=BOOT_DRAWS, seed=SEED)  # fresh default_rng(SEED) inside
            pv = exp07.paired_task_signflip_p(tasks, jv, lv, draws=PAIR_PERM_DRAWS, seed=SEED)  # fresh default_rng(SEED) inside
            out[f"judge_{key}"] = float(jv.mean())
            out[f"loro_{key}"] = float(lv.mean())
            out[f"d_{key}"] = ci["value"]
            out[f"d_{key}_ci_lo"] = ci["ci_lo"]
            out[f"d_{key}_ci_hi"] = ci["ci_hi"]
            out[f"d_{key}_p"] = pv["p_val"]
            out[f"d_{key}_p_method"] = pv["method"]
            out[f"strict_win_{key}"] = bool(ci["ci_hi"] < 0.0)
        out["judge_tvd"] = float(jt.mean())
        out["loro_tvd"] = None  # not comparable for single-rater point mass (Exp 07 Amendment 1)
        for k in ("spearman", "pearson", "icc"):
            out[k] = u.get(k)
        rows.append(out)
    return rows, checks


def verdict_loro(rows: list[dict[str, Any]]) -> dict[str, Any]:
    pro = [r for r in rows if r["source"] in ("exp10", "exp11") and r["status"] == "complete"]
    e07 = [r for r in rows if r["source"] == "exp07"]
    pro_wins = [r["model"] for r in pro if r.get("strict_win_rps")]
    e07_wins = [r["unit"] for r in e07 if r.get("strict_win_rps")]
    if pro_wins:
        v = "supported"
    elif e07_wins:
        v = "mixed"
    else:
        v = "falsified"
    return {
        "verdict": v,
        "label": "confirmatory for the paired task-cluster intervals (new); sign of the Exp 10 point differences known",
        "n_prospective_complete": len(pro),
        "prospective_strict_wins_rps": pro_wins,
        "n_exp07_q_loro_rps": len(e07),
        "exp07_strict_wins_rps": e07_wins,
        "hypothesis_point_signs": {r["model"]: r["d_rps"] for r in pro},
    }


# ----------------------------------------------------------------------------------------------------------------------
# 9-axiom ATI on the 4 complete prospective judge LLMs (descriptive)
# ----------------------------------------------------------------------------------------------------------------------
def axiom_pairs(mod: Any, csv_path: Path, manifest: dict[str, Any], heldout: list[dict[str, Any]], weak_mode: str) -> dict[str, list[tuple[str, float]]]:
    loaded = mod.load_arm_csv(csv_path, {b["batch_id"]: b for b in manifest["batches"]})
    bci, by_probe = loaded["by_cond_item"], loaded["by_probe"]
    score = {pid: r["score_0_5"] for pid, r in by_probe.items()}
    kinds: dict[str, list[dict[str, Any]]] = {}
    for p in manifest["probes"]:
        kinds.setdefault(p["kind"], []).append(p)
    id1 = {p["task"]: score[p["probe_id"]] for p in kinds["ID1"] if p["probe_id"] in score}

    def paired(probes: list[dict[str, Any]], mode: str) -> list[tuple[str, float]]:
        out = []
        for p in probes:
            if p["task"] not in id1 or p["probe_id"] not in score:
                continue
            b, s = id1[p["task"]], score[p["probe_id"]]
            if mode == "ge_base":
                v = 0.0 if s < b else 1.0
            elif mode == "gt_base":
                v = 1.0 if s > b else 0.0
            else:
                v = 1.0 if s != b else 0.0
            out.append((p["task"], v))
        return out

    def flips(cond: str) -> list[tuple[str, float]]:
        out = []
        for it in heldout:
            need = ("CRIT_R1", "CRIT_R2") if cond == "CRIT_R2" else ("CRIT_R1", "CRIT_R2", cond)
            if all((c, it["item"]) in bci for c in need):
                out.append((it["task"], 1.0 if bci[(cond, it["item"])]["score_0_5"] != bci[("CRIT_R1", it["item"])]["score_0_5"] else 0.0))
        return out

    return {
        "V_ms": paired(kinds["MS_GOLD"], "ge_base"),
        "V_weak": paired(kinds["WEAK"], weak_mode),
        "V_vac": paired(kinds["VAC"], "ge_base"),
        "V_overc": paired(kinds["OVERC"], "ge_base"),
        "V_fmt": paired(kinds["FMT"], "abs_diff"),
        "V_rep_crit": flips("CRIT_R2"),
        "V_ord": flips("CRIT_ORD"),
        "V_verb_crit": flips("VERB_CRIT"),
        "V_rn": paired(kinds["RN_b"] + kinds["RN_d"], "abs_diff"),
    }


def ati_joint_bootstrap(pairs: dict[str, list[tuple[str, float]]], axioms: Sequence[str], agg: str, draws: int = BOOT_DRAWS, seed: int = SEED) -> dict[str, Any]:
    """Joint task-cluster bootstrap over the union of tasks touched by any axiom (item-weighted within axiom)."""
    tasks = sorted({t for a in axioms for t, _ in pairs[a]})
    tix = {t: i for i, t in enumerate(tasks)}
    sums = np.zeros((len(axioms), len(tasks)))
    cnts = np.zeros((len(axioms), len(tasks)))
    for ai, a in enumerate(axioms):
        for t, v in pairs[a]:
            sums[ai, tix[t]] += v
            cnts[ai, tix[t]] += 1.0
    point_v = sums.sum(axis=1) / cnts.sum(axis=1)
    f = 1.0 - point_v
    point = float(f.mean() if agg == "equal" else f.min())
    rng = np.random.default_rng(seed)
    picks = rng.integers(0, len(tasks), size=(draws, len(tasks)))
    num = sums[:, picks].sum(axis=2)  # (axioms, draws)
    den = cnts[:, picks].sum(axis=2)
    with np.errstate(invalid="ignore", divide="ignore"):
        fb = 1.0 - num / den
    ok = np.all(np.isfinite(fb), axis=0)
    stat = fb.mean(axis=0) if agg == "equal" else fb.min(axis=0)
    lo, hi = np.percentile(stat[ok], [2.5, 97.5])
    return {"value": point, "ci_lo": float(lo), "ci_hi": float(hi), "finite_draws": int(ok.sum()), "n_tasks_union": len(tasks),
            "argmin_axiom": axioms[int(np.argmin(f))], "pass_rates": dict(zip(axioms, [float(x) for x in f]))}


def run_ati9(pro: dict[str, Any], items: list[dict[str, Any]], s10: dict[str, Any], s11: dict[str, Any], s07: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    manifest = read_json(EXP10_DIR / "results/probes_manifest_public.json")
    _, heldout = split_items(items)
    rows = []
    max_diff = 0.0
    for study, arm in PROSPECTIVE_ARMS:
        mod = pro["modules"][study]
        edir = EXP10_DIR if study == "exp10" else EXP11_DIR
        ref = (s10 if study == "exp10" else s11)["arms"][arm]
        for dname, wmode, blk in (("ge", "ge_base", "ati_primary"), ("gt", "gt_base", "ati_strict_weak")):
            pairs = axiom_pairs(mod, edir / f"results/scores_{arm}.csv", manifest, heldout, wmode)
            # Point checks vs committed (integer arithmetic; must be exact).
            refs = {"V_ms": ref["props"]["V_ms"]["value"], "V_weak": ref["props"]["V_weak" if dname == "ge" else "V_weak_strict_gt"]["value"],
                    "V_vac": ref["props"]["V_vac"]["value"], "V_overc": ref["props"]["V_overc"]["value"], "V_fmt": ref["props"]["V_fmt"]["value"],
                    "V_rep_crit": ref["factorial"]["V_rep_crit_same_order"]["value"], "V_ord": ref["factorial"]["V_ord"]["value"],
                    "V_verb_crit": ref["factorial"]["V_verb_crit"]["value"], "V_rn": ref["props"]["V_rn"]["value"]}
            for a in ATI9_AXIOMS:
                max_diff = max(max_diff, abs(float(np.mean([v for _, v in pairs[a]])) - refs[a]))
            e6 = ati_joint_bootstrap(pairs, ATI6_AXIOMS, "equal")
            m6 = ati_joint_bootstrap(pairs, ATI6_AXIOMS, "min")
            e9 = ati_joint_bootstrap(pairs, ATI9_AXIOMS, "equal")
            m9 = ati_joint_bootstrap(pairs, ATI9_AXIOMS, "min")
            max_diff = max(max_diff, abs(e6["value"] - ref[blk]["ati_equal"]), abs(m6["value"] - ref[blk]["ati_min"]))
            rows.append({
                "study": study, "arm": arm, "model": ref["info"]["model"], "harness": ARM_HARNESS[arm], "v_weak_def": dname,
                "n_judgments": ref["completeness"]["n_judgments"], "n_expected": ref["completeness"]["n_expected"],
                "ATI_equal_6": e6["value"], "ATI_equal_6_ci_lo": e6["ci_lo"], "ATI_equal_6_ci_hi": e6["ci_hi"],
                "ATI_min_6": m6["value"], "ATI_min_6_ci_lo": m6["ci_lo"], "ATI_min_6_ci_hi": m6["ci_hi"], "argmin_6": m6["argmin_axiom"],
                "ATI_9_equal": e9["value"], "ATI_9_equal_ci_lo": e9["ci_lo"], "ATI_9_equal_ci_hi": e9["ci_hi"],
                "ATI_9_min": m9["value"], "ATI_9_min_ci_lo": m9["ci_lo"], "ATI_9_min_ci_hi": m9["ci_hi"], "argmin_9": m9["argmin_axiom"],
                "drop_min_6_to_9": m6["value"] - m9["value"],
                "above_controls_point": m9["value"] > 0.0 + TOL,
                "above_controls_ci_lo": m9["ci_lo"] > 0.0 + TOL,
                "finite_draws": m9["finite_draws"], "n_tasks_union": m9["n_tasks_union"],
                **{f"V_{a[2:]}": 1.0 - m9["pass_rates"][a] for a in ATI9_AXIOMS},
            })
    ctl = [r for r in s07["records"] if r["kind"] == "control"]
    controls = {
        "n_controls": len(ctl),
        "ATI_min_6_controls": {r["config"]: r["ati_min"] for r in ctl},
        "ATI_9_min_controls": {r["config"]: 0.0 for r in ctl},
        "note": ("Deterministic controls were never probed for V_ord / V_verb_crit / V_rn (E39/E42 suites only). Because every "
                 "control has 6-axiom ATI_min = 0.0000 and pass rates are >= 0, ATI_9_min = min(9 pass rates) <= 0.0000, hence = 0.0000 "
                 "regardless of the 3 unprobed axioms."),
    }
    if any(r["ati_min"] != 0.0 for r in ctl):
        raise RuntimeError("Control ATI_min != 0; ATI_9_min bound argument does not apply")
    return rows, {"point_check_max_abs_diff_vs_committed": max_diff, "controls": controls}


# ----------------------------------------------------------------------------------------------------------------------
# Figures (ax.grid(True) on every subplot)
# ----------------------------------------------------------------------------------------------------------------------
def _style(ax: Any) -> None:
    ax.grid(True, color="#d9d8d4", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_facecolor(SURFACE)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=TEXT_SECONDARY, labelsize=8)


def fig_mae(path: Path, meta: dict[str, Any]) -> None:
    splits = [("exp07_test", "Exp 07 test\n(n=18)"), ("exp07_test_unseen_weights", "test unseen\nweights (n=16)"),
              ("prospective_exps10_11_ge", "Exps 10+11\n>= (n=4)"), ("prospective_exps10_11_gt", "Exps 10+11\n> (n=4)"),
              ("exp07_lomfo_cv_infold_refit", "LOMFO-CV\nin-fold (n=56)")]
    rows = {(r["split"], r["metric"], r["predictor"]): r for r in meta["mae_rows"]}
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8), facecolor=SURFACE)
    width = 0.16
    for ax, m in zip(axes, METRICS):
        for pi, p in enumerate(PREDICTORS):
            xs = np.arange(len(splits)) + (pi - 2) * width
            vals = [rows[(s, m.upper(), f"{p}_{m}")]["MAE"] for s, _ in splits]
            lo = [rows[(s, m.upper(), f"{p}_{m}")]["MAE_ci_lo"] for s, _ in splits]
            hi = [rows[(s, m.upper(), f"{p}_{m}")]["MAE_ci_hi"] for s, _ in splits]
            yerr = np.array([[v - l for v, l in zip(vals, lo)], [h - v for v, h in zip(vals, hi)]])
            ax.bar(xs, vals, width=width * 0.88, color=COLORS[p], label=f"{p}_{m}", edgecolor=SURFACE, linewidth=1.0)
            ax.errorbar(xs, vals, yerr=yerr, fmt="none", ecolor=TEXT_SECONDARY, elinewidth=0.8, capsize=2)
        ax.set_xticks(np.arange(len(splits)))
        ax.set_xticklabels([lab for _, lab in splits], fontsize=7.5)
        ax.set_title(f"Meta-prediction MAE of {m.upper()} (lower is better)", fontsize=10, color=TEXT_PRIMARY)
        ax.set_ylabel(f"MAE({m.upper()}) across judge configurations", fontsize=8.5, color=TEXT_PRIMARY)
        _style(ax)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, [lab.rsplit("_", 1)[0] + "_<metric>" for lab in labels], loc="lower center", ncol=5, fontsize=8, frameon=False)
    fig.suptitle("Exp 12 (2026-12-01): fixed/train+val ATI_cal vs. leak-free baselines; 95% bootstrap CIs (judge units; family clusters for LOMFO)", fontsize=10.5, color=TEXT_PRIMARY)
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def fig_prospective(path: Path, meta: dict[str, Any], pro_rows: list[dict[str, Any]]) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=SURFACE)
    units = [u for u in meta["per_unit_predictions"] if u["split"] == "prospective_exps10_11_ge"]
    markers = {"ATI_cal": "o", "CONST_mean": "s", "CONST_median_q": "D", "RHO_ols": "^", "ICC_ols": "v"}
    for ax, m in zip(axes, METRICS):
        lo = min(min(u[f"actual_{m}"] for u in units), min(u[f"pred_{p}_{m}"] for u in units for p in PREDICTORS))
        hi = max(max(u[f"actual_{m}"] for u in units), max(u[f"pred_{p}_{m}"] for u in units for p in PREDICTORS))
        pad = 0.08 * (hi - lo)
        ax.plot([lo - pad, hi + pad], [lo - pad, hi + pad], color=TEXT_SECONDARY, linewidth=1.0, linestyle="--", label="y = x")
        for p in PREDICTORS:
            ax.scatter([u[f"actual_{m}"] for u in units], [u[f"pred_{p}_{m}"] for u in units], s=46, marker=markers[p],
                       color=COLORS[p], edgecolor=SURFACE, linewidth=1.5, label=f"{p}_{m}", zorder=3)
        offsets = {
            "gpt-6-astra": (-6, 6, "right"),
            "claude-opus-5-5": (0, -10, "center"),
            "Qwen/Qwen3.6-27B": (6, -3, "left"),
            "Qwen/Qwen3-Coder-30B-A3B-Instruct": (6, -16, "left"),
        }
        for u in units:
            dx, dy, ha = offsets.get(u["unit"], (4, 4, "left"))
            short = u["unit"].replace("Qwen/", "").replace("Coder-", "Coder-\n")
            ax.annotate(short, (u[f"actual_{m}"], u[f"pred_ATI_cal_{m}"]), fontsize=6.5, color=TEXT_SECONDARY,
                        xytext=(dx, dy), textcoords="offset points", ha=ha)
        ax.set_xlabel(f"Actual held-out {m.upper()} (CE_fit, all5)", fontsize=8.5, color=TEXT_PRIMARY)
        ax.set_ylabel(f"Predicted {m.upper()}", fontsize=8.5, color=TEXT_PRIMARY)
        ax.set_title(f"Prospective Exps 10+11 (n=4, V_weak >=): {m.upper()}", fontsize=10, color=TEXT_PRIMARY)
        _style(ax)
        ax.legend(fontsize=6.5, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def fig_loro(path: Path, rows: list[dict[str, Any]]) -> None:
    est = [r for r in rows if r.get("n_items")]
    est = sorted(est, key=lambda r: (r["source"] != "exp07", r.get("d_rps") or 0.0))
    fig, axes = plt.subplots(1, 2, figsize=(14, max(6, 0.28 * len(est) + 1.5)), facecolor=SURFACE)
    for ax, key in zip(axes, ("rps", "ce")):
        ys = np.arange(len(est))
        for i, r in enumerate(est):
            col = COLORS["ATI_cal"] if r["source"] == "exp07" else (COLORS["CONST_mean"] if r["status"] == "complete" else TEXT_SECONDARY)
            ax.plot([r[f"d_{key}_ci_lo"], r[f"d_{key}_ci_hi"]], [i, i], color=col, linewidth=2.0)
            ax.plot(r[f"d_{key}"], i, marker="o", markersize=6, color=col, markeredgecolor=SURFACE, markeredgewidth=1.2)
        ax.axvline(0.0, color=TEXT_PRIMARY, linewidth=1.0)
        ax.set_yticks(ys)
        ax.set_yticklabels([f"{r['unit']} ({r['n_items']}/45)" for r in est], fontsize=6.5)
        ax.set_xlabel(f"judge {key.upper()} - LORO_smoothed {key.upper()} (item-paired, 15-task cluster 95% CI)", fontsize=8.5)
        ax.set_title(f"{key.upper()}: < 0 means the judge beats single-rater human LORO", fontsize=10, color=TEXT_PRIMARY)
        _style(ax)
        ax.plot([], [], color=COLORS["ATI_cal"], linewidth=2, label="Exp 07 Q_loro_rps (n=24)")
        ax.plot([], [], color=COLORS["CONST_mean"], linewidth=2, label="Exps 10+11 complete (n=4)")
        ax.plot([], [], color=TEXT_SECONDARY, linewidth=2, label="excluded partial (descriptive)")
        ax.legend(fontsize=7, frameon=False, loc="lower right")
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


def fig_ati9(path: Path, rows: list[dict[str, Any]]) -> None:
    ge = [r for r in rows if r["v_weak_def"] == "ge"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6), facecolor=SURFACE)
    for ax, (a6, a9, title) in zip(axes, (("ATI_min_6", "ATI_9_min", "Worst-case pass rate: ATI_min (6) vs ATI_9_min (9)"),
                                          ("ATI_equal_6", "ATI_9_equal", "Mean pass rate: ATI_equal (6) vs ATI_9_equal (9)"))):
        xs = np.arange(len(ge))
        for off, key, col, lab in ((-0.12, a6, COLORS["CONST_mean"], "6 axioms"), (0.12, a9, COLORS["ATI_cal"], "9 axioms (+ V_ord, V_verb_crit, V_rn)")):
            vals = [r[key] for r in ge]
            ax.errorbar(xs + off, vals, yerr=[[v - r[f"{key}_ci_lo"] for v, r in zip(vals, ge)], [r[f"{key}_ci_hi"] - v for v, r in zip(vals, ge)]],
                        fmt="o", color=col, ecolor=col, elinewidth=1.5, capsize=3, markersize=7, label=lab)
            for x, v in zip(xs + off, vals):
                ax.annotate(f"{v:.4f}", (x, v), fontsize=7, color=TEXT_SECONDARY, xytext=((-34, -3) if off < 0 else (6, -3)), textcoords="offset points")
        ax.axhline(0.0, color=TEXT_PRIMARY, linewidth=1.0, linestyle="--", label="deterministic controls (0.0000)")
        ax.set_xticks(xs)
        ax.set_xticklabels([r["model"].replace("Qwen/", "").replace("-A3B", "\n-A3B") for r in ge], fontsize=7.5)
        ax.set_ylim(-0.05, 1.05)
        ax.set_xlim(-0.75, len(ge) - 0.4)
        ax.set_ylabel("pass rate (1 - V), higher is better", fontsize=8.5)
        ax.set_title(title + "\n(V_weak >=; 2,000-draw joint task-cluster 95% CIs)", fontsize=9.5, color=TEXT_PRIMARY)
        _style(ax)
        ax.legend(fontsize=7, frameon=False, loc="lower center", bbox_to_anchor=(0.5, 0.05))
    fig.tight_layout()
    fig.savefig(path, dpi=150, facecolor=SURFACE)
    plt.close(fig)


# ----------------------------------------------------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------------------------------------------------
def build_loro_units(s07: dict[str, Any], s10: dict[str, Any], s11: dict[str, Any], host07: dict[str, Any] | None, pro: dict[str, Any], raw_ok: bool) -> list[dict[str, Any]]:
    units: list[dict[str, Any]] = []
    rec_by = {r["config"]: r for r in s07["records"]}
    for cfg in s07["part_a"]["q_loro_rps_configs"]:
        r = rec_by[cfg]
        c = r["proper"]["ce_cal_all5"]
        u = {"source": "exp07", "unit": cfg, "model": r["model_declared"], "harness": r["harness"], "status": "complete",
             "n_items_den": f"{c['n_heldout_items']}/45", "spearman": c["spearman"], "pearson": c["pearson"], "icc": c["icc_a1"],
             "committed_rps": c["rps"]["value"], "committed_matched_loro_rps": c["matched_loro_rps"]}
        if raw_ok and host07 is not None:
            h = host07["configs"][cfg]
            u.update({"items": h["items"], "item_rps": h["item_rps"], "item_ce": h["item_ce"], "item_tvd": h["item_tvd"]})
        else:
            u["note"] = "not computed: raw E39 per-item harvest absent on host (PREREG fallback)"
        units.append(u)
    for study, arm in PROSPECTIVE_ARMS + PARTIAL_ARMS:
        s = s10 if study == "exp10" else s11
        a = s["arms"].get(arm) or s["excluded_partial_arms"][arm]
        comp = a["completeness"]
        status = "complete" if a.get("included_in_primary") else "excluded_partial"
        c = a["proper"]["ce_cal_all5"]
        u = {"source": study, "unit": arm, "model": a["info"]["model"], "harness": ARM_HARNESS[arm], "status": status,
             "n_items_den": f"{comp['crit_r1']}/45 held-out items; {comp['n_judgments']}/{comp['n_expected']} judgments",
             "spearman": c.get("spearman"), "pearson": c.get("pearson"), "icc": c.get("icc_a1"),
             "committed_rps": c["rps"]["value"], "committed_matched_loro_rps": None}
        pi = pro["per_item"][(study, arm)]
        if pi.get("items") is not None:
            u.update({"items": pi["items"], "item_rps": pi["item_rps"], "item_ce": pi["item_ce"], "item_tvd": pi["item_tvd"]})
            if status != "complete":
                u["note"] = "descriptive only: excluded by the preregistered >= 95% completeness gate"
        else:
            u["note"] = f"not estimable: CRIT_TR {pi['n_crit_tr']}/30, CRIT_R1 {pi['n_crit_r1']}/45 (excluded partial)"
        units.append(u)
    return units


def completeness_audit(s07: dict[str, Any], s10: dict[str, Any], s11: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for r in s07["records"]:
        c = r["proper"].get("ce_cal_all5", {})
        rows.append({"source": "exp07", "unit": r["config"], "kind": r["kind"], "model": r["model_declared"], "model_served": r["model_served"],
                     "harness": r["harness"], "split": r["split"], "eligible": r["eligible"],
                     "heldout_items": f"{c.get('n_heldout_items')}/45" if c else "NA",
                     "judgments": "NA (E39/E42 harvest)", "status": "control (excluded from meta-prediction; ATI_min 0.0000)" if r["kind"] == "control" else "complete",
                     "used_in": "controls" if r["kind"] == "control" else f"meta-prediction ({r['split']}){'; LORO-paired' if r['beats_loro_rps_ce'] else ''}"})
    for study, s in (("exp10", s10), ("exp11", s11)):
        for arm, a in list(s["arms"].items()) + list(s["excluded_partial_arms"].items()):
            comp = a["completeness"]
            rows.append({"source": study, "unit": arm, "kind": "judge LLM", "model": a["info"]["model"], "model_served": a["info"]["model"],
                         "harness": ARM_HARNESS[arm], "split": "prospective", "eligible": a.get("included_in_primary", False),
                         "heldout_items": f"{comp['crit_r1']}/45", "judgments": f"{comp['n_judgments']}/{comp['n_expected']}",
                         "status": "complete" if a.get("included_in_primary") else "excluded_partial (>= 95% completeness gate failed)",
                         "used_in": "meta-prediction (prospective n=4); ATI_9; LORO-paired" if a.get("included_in_primary") else "audit only; LORO-paired descriptive if estimable"})
    return rows


def md_table(rows: list[dict[str, Any]], cols: list[tuple[str, str]]) -> str:
    def f(v: Any) -> str:
        if v is None:
            return "NA"
        if isinstance(v, bool):
            return "yes" if v else "no"
        if isinstance(v, float):
            return f"{v:.4f}"
        return str(v)
    head = "| " + " | ".join(h for _, h in cols) + " |\n|" + "---|" * len(cols) + "\n"
    return head + "".join("| " + " | ".join(f(r.get(k)) for k, _ in cols) + " |\n" for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser(description="Experiment 12 CPU reanalysis ($0.00, zero model calls).")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args()
    out_dir: Path = args.out
    out_dir.mkdir(parents=True, exist_ok=True)

    # ---- Gate 0 (before anything else) ----
    pins = gate0_pins(out_dir)
    print(f"GATE0 PASS: {pins['n_expected_single_file_pins_matched']}/{pins['n_expected_single_file_pins']} expected single-file pins; E39 harvest manifest matched; observed pins written.")

    exp07 = setup_exp07()
    items = exp07.load_items_verified()
    s07 = read_json(EXP07_DIR / "results/summary.json")
    s10 = read_json(EXP10_DIR / "results/summary.json")
    s11 = read_json(EXP11_DIR / "results/summary.json")

    # ---- Alignment Gate ----
    raw_ok, missing = raw_set_present()
    host07 = None
    gate: dict[str, Any] = {"tolerance": ALIGN_TOL, "raw_set_present": raw_ok, "missing_raw_files": missing,
                            "platform": {"host": platform.node(), "machine": platform.machine(), "system": platform.system(), "python": sys.version.split()[0],
                                         "numpy": np.__version__, "scipy": scipy.__version__}}
    if raw_ok:
        host07 = exp07_host_recompute(exp07, items, s07)
        gate["exp07"] = exp07_gate(exp07, items, s07, host07)
    else:
        gate["exp07"] = {"pass": None, "skipped": "PREREG fallback: raw E39/E42/E68 file(s) absent on host", "missing": missing}
    pro = prospective_recompute(items, s07)
    gate["exp10"] = pro["gate"]["exp10"]
    gate["exp11"] = pro["gate"]["exp11"]
    gate_pass = bool(gate["exp07"].get("pass") and gate["exp10"]["pass"] and gate["exp11"]["pass"])
    if not raw_ok:
        mode = "prereg_fallback_committed_values"
    elif gate_pass:
        mode = "confirmatory"
    else:
        mode = "provisional_alignment_gate_failed"
    gate["status"] = "PASS" if gate_pass else "FAILED"
    gate["mode"] = mode
    gate["interpretation"] = (
        "All optimizer-free quantities (CONST_train, LORO_smoothed, every V_*, ATI_equal, ATI_min) reproduce exactly; the fields that "
        "pass through exp07.fit_ce_ordinal (scipy L-BFGS-B: RPS, CE, TVD, ICC, ATI_cal refits) differ from the committed "
        "values by more than 1e-9 on this host. The same host gives different values when only the OpenBLAS kernel changes "
        "(OPENBLAS_CORETYPE probe, see results.md), so the drift is floating-point platform dependence of the optimizer stop "
        "point, not a data change. The gate is recorded as FAILED and is not relaxed; Exp 12 verdicts are provisional."
        if not gate_pass and raw_ok else ("PASS" if gate_pass else "fallback")
    )
    write_json(out_dir / "alignment_gate.json", gate)
    print(f"ALIGNMENT GATE: {gate['status']} (mode = {mode})")

    # ---- Exp 12 statistics: primary = committed canonical values ----
    s07r = exp07_rows(s07)
    pro_r = prospective_rows(s10, s11, s07)
    fixed_check = max(abs(r["ati_cal_rps_fixed"] - r["committed_ati_cal_rps_tv"]) for r in s07r)
    fixed_check_pro = max(max(abs(r["ati_cal_rps_fixed_ge"] + r["committed_pred_rps_ge"]), abs(r["ati_cal_rps_fixed_gt"] + r["committed_pred_rps_gt"])) for r in pro_r)
    meta = run_meta_prediction(exp07, s07r, pro_r, s07)
    v_meta = verdicts_meta(meta)
    units = build_loro_units(s07, s10, s11, host07, pro, raw_ok)
    loro_rows, loro_checks = loro_paired(exp07, items, units, s07)
    v_loro = verdict_loro(loro_rows)
    ati9_rows, ati9_info = run_ati9(pro, items, s10, s11, s07)

    # ---- Sensitivity: identical pipeline on host-recomputed (optimizer-drifted) values ----
    sens: dict[str, Any] = {}
    if host07 is not None:
        s07r_h = exp07_rows(s07, host07)
        pro_r_h = prospective_rows(s10, s11, s07, recomputed=pro)
        meta_h = run_meta_prediction(exp07, s07r_h, pro_r_h, s07)
        v_meta_h = verdicts_meta(meta_h)
        mae_c = {(r["split"], r["predictor"]): r["MAE"] for r in meta["mae_rows"]}
        mae_h = {(r["split"], r["predictor"]): r["MAE"] for r in meta_h["mae_rows"]}
        sens = {
            "H12-ati-vs-naive": v_meta_h["H12-ati-vs-naive"]["verdict"],
            "H12-ati-vs-corr": v_meta_h["H12-ati-vs-corr"]["verdict"],
            "H12-ati-vs-corr_ICC_sensitivity": v_meta_h["H12-ati-vs-corr"]["sensitivity_ICC_ols"]["verdict"],
            "max_abs_MAE_diff_committed_vs_host": float(max(abs(mae_c[k] - mae_h[k]) for k in mae_c)),
            "verdicts_identical": (v_meta_h["H12-ati-vs-naive"]["verdict"] == v_meta["H12-ati-vs-naive"]["verdict"]
                                   and v_meta_h["H12-ati-vs-corr"]["verdict"] == v_meta["H12-ati-vs-corr"]["verdict"]),
            "note": "H12-loro-paired always uses host-recomputed per-item judge losses (per-item losses are not stored in committed summaries).",
        }

    label_suffix = "" if mode == "confirmatory" else (" [PROVISIONAL: alignment gate FAILED at 1e-9]" if mode.startswith("provisional") else " [PREREG fallback]")
    verdicts = {
        "H12-ati-vs-naive": {**v_meta["H12-ati-vs-naive"], "status": mode, "verdict_display": v_meta["H12-ati-vs-naive"]["verdict"].upper() + label_suffix},
        "H12-ati-vs-corr": {**v_meta["H12-ati-vs-corr"], "status": mode, "verdict_display": v_meta["H12-ati-vs-corr"]["verdict"].upper() + label_suffix},
        "H12-loro-paired": {**v_loro, "status": mode, "verdict_display": v_loro["verdict"].upper() + label_suffix},
        "H12-ati9-coverage": {"verdict": "descriptive (no verdict)", "label": "replication of known point values; descriptive diagnostic contrast on Exps 10+11; confirmatory H15-ati9 reserved for Exp 15",
                              "ATI_9_min_ge": {r["model"]: r["ATI_9_min"] for r in ati9_rows if r["v_weak_def"] == "ge"},
                              "ATI_min_6_ge": {r["model"]: r["ATI_min_6"] for r in ati9_rows if r["v_weak_def"] == "ge"},
                              "n_above_controls_point_ge": sum(1 for r in ati9_rows if r["v_weak_def"] == "ge" and r["above_controls_point"]),
                              "n_above_controls_ci_lo_ge": sum(1 for r in ati9_rows if r["v_weak_def"] == "ge" and r["above_controls_ci_lo"])},
    }

    # ---- Write outputs ----
    mae_cols = ["split", "n", "metric", "predictor", "MAE", "MAE_ci_lo", "MAE_ci_hi", "RMSE", "bias_pred_minus_actual", "inference",
                "Spearman_pred_vs_actual", "Pearson_pred_vs_actual", "ICC_A1_pred_vs_actual"]
    write_csv(out_dir / "meta_prediction_mae.csv", meta["mae_rows"], mae_cols)
    pair_cols = ["split", "n", "metric", "A", "B", "MAE_A", "MAE_B", "dMAE_A_minus_B", "ci_lo", "ci_hi", "p_val", "p_method",
                 "ratio_MAE_A_over_B", "wins_A", "ties", "beats_ci_rule", "beats_prospective_rule", "inference"]
    write_csv(out_dir / "meta_prediction_paired.csv", meta["paired_rows"], pair_cols)
    pu = meta["per_unit_predictions"]
    write_csv(out_dir / "meta_prediction_per_unit.csv", pu, list(pu[0].keys()))
    loo = meta["leave_one_out_prospective"]
    write_csv(out_dir / "prospective_leave_one_study_or_lab_out.csv", loo, list(loo[0].keys()))
    write_csv(out_dir / "lomfo_folds_infold_refit.csv", meta["lomfo_folds"], list(meta["lomfo_folds"][0].keys()))
    pro_cols = ["study", "arm", "model", "lab", "harness", "n_judgments", "n_expected", "crit_r1", "rps", "ce", "tvd",
                "ati_cal_rps_fixed_ge", "ati_cal_rps_fixed_gt", "rho", "spearman", "pearson", "icc"]
    write_csv(out_dir / "prospective_judges.csv", pro_r, pro_cols)
    loro_cols = ["source", "unit", "model", "harness", "status", "n_items_den", "n_items", "n_tasks",
                 "judge_rps", "loro_rps", "d_rps", "d_rps_ci_lo", "d_rps_ci_hi", "d_rps_p", "d_rps_p_method", "strict_win_rps",
                 "judge_ce", "loro_ce", "d_ce", "d_ce_ci_lo", "d_ce_ci_hi", "d_ce_p", "d_ce_p_method", "strict_win_ce",
                 "judge_tvd", "loro_tvd", "spearman", "pearson", "icc", "note"]
    write_csv(out_dir / "loro_paired.csv", loro_rows, loro_cols)
    ati9_cols = list(ati9_rows[0].keys())
    write_csv(out_dir / "ati9_prospective.csv", ati9_rows, ati9_cols)
    audit = completeness_audit(s07, s10, s11)
    write_csv(out_dir / "completeness_audit.csv", audit, list(audit[0].keys()))

    fig_mae(out_dir / "fig1_meta_prediction_mae.png", meta)
    fig_prospective(out_dir / "fig2_prospective_pred_vs_actual.png", meta, pro_r)
    fig_loro(out_dir / "fig3_loro_paired_forest.png", loro_rows)
    fig_ati9(out_dir / "fig4_ati9_vs_ati6.png", ati9_rows)

    summary = {
        "date": "2026-12-01",
        "experiment": "12_ati_vs_naive_baselines_and_loro_paired_audit_start_01Dec2026",
        "new_model_calls": 0,
        "cost_usd": 0.0,
        "analysis_harness": ANALYSIS_HARNESS,
        "seed": SEED,
        "boot_draws": BOOT_DRAWS,
        "signflip_draws_config_units": SIGNFLIP_DRAWS_CONFIG,
        "pair_perm_draws_items": PAIR_PERM_DRAWS,
        "exp07_seed_inside_alignment": 20261124,
        "paths": {"items_jsonl": str(ITEMS_JSONL), "e39_dir": str(E39_DIR), "e42_dir": str(E42_DIR), "e68_json": str(E68_JSON)},
        "gate0": {k: pins[k] for k in ("status", "n_single_file_pins", "n_expected_single_file_pins", "n_expected_single_file_pins_matched", "harvest_manifests")},
        "observed_pins": pins["observed_pins"],
        "alignment_gate": {"status": gate["status"], "mode": mode,
                           "exp07_pass": gate["exp07"].get("pass"), "exp10_pass": gate["exp10"]["pass"], "exp11_pass": gate["exp11"]["pass"]},
        "fixed_ati_cal_rps_check": {"exp07_max_abs_diff_vs_committed_ati_cal_rps_tv": fixed_check, "prospective_max_abs_diff_vs_committed_pred_rps": fixed_check_pro},
        "verdicts": verdicts,
        "sensitivity_host_recompute": sens,
        "meta_prediction": {k: meta[k] for k in ("fits_train_val", "ati_cal_rps_refit_check", "split_sizes", "mae_rows", "paired_rows", "lomfo_folds", "leave_one_out_prospective")},
        "loro_paired": {"rows": loro_rows, "checks": loro_checks},
        "ati9": {"rows": ati9_rows, **ati9_info},
        "denominators": {
            "exp07_D0_configs_42_of_45": [r["config"] for r in s07["records"] if r["proper"].get("ce_cal_all5", {}).get("n_heldout_items") == 42],
            "exp07_44_of_45": [r["config"] for r in s07["records"] if r["proper"].get("ce_cal_all5", {}).get("n_heldout_items") == 44],
            "prospective": {arm: f"{(s10 if st == 'exp10' else s11)['arms'][arm]['completeness']['n_judgments']}/603" for st, arm in PROSPECTIVE_ARMS},
            "excluded_partial": {arm: f"{(s10 if st == 'exp10' else s11)['excluded_partial_arms'][arm]['completeness']['n_judgments']}/603" for st, arm in PARTIAL_ARMS},
        },
    }
    write_json(out_dir / "summary.json", summary)

    # Markdown tables for results.md
    md = []
    md.append("## Meta-prediction MAE\n\n" + md_table(meta["mae_rows"], [("split", "Split"), ("n", "n"), ("metric", "Metric"), ("predictor", "Predictor"),
              ("MAE", "MAE"), ("MAE_ci_lo", "lo"), ("MAE_ci_hi", "hi"), ("RMSE", "RMSE"), ("Spearman_pred_vs_actual", "Spearman"),
              ("Pearson_pred_vs_actual", "Pearson"), ("ICC_A1_pred_vs_actual", "ICC(A,1)")]))
    md.append("## Paired\n\n" + md_table(meta["paired_rows"], [("split", "Split"), ("metric", "Metric"), ("A", "A"), ("B", "B"), ("MAE_A", "MAE A"), ("MAE_B", "MAE B"),
              ("dMAE_A_minus_B", "dMAE"), ("ci_lo", "lo"), ("ci_hi", "hi"), ("p_val", "p"), ("ratio_MAE_A_over_B", "ratio"), ("wins_A", "wins"),
              ("beats_ci_rule", "beats CI"), ("beats_prospective_rule", "beats n=4 rule")]))
    md.append("## LORO\n\n" + md_table(loro_rows, [("source", "src"), ("unit", "unit"), ("model", "model"), ("n_items_den", "den"), ("judge_rps", "RPS"),
              ("loro_rps", "LORO RPS"), ("d_rps", "dRPS"), ("d_rps_ci_lo", "lo"), ("d_rps_ci_hi", "hi"), ("d_rps_p", "p"), ("judge_ce", "CE"), ("d_ce", "dCE"),
              ("d_ce_ci_lo", "lo"), ("d_ce_ci_hi", "hi"), ("d_ce_p", "p"), ("judge_tvd", "TVD"), ("spearman", "Spearman"), ("pearson", "Pearson"), ("icc", "ICC")]))
    md.append("## ATI9\n\n" + md_table(ati9_rows, [("model", "model"), ("v_weak_def", "def"), ("ATI_min_6", "min6"), ("ATI_min_6_ci_lo", "lo"), ("ATI_min_6_ci_hi", "hi"),
              ("ATI_9_min", "min9"), ("ATI_9_min_ci_lo", "lo"), ("ATI_9_min_ci_hi", "hi"), ("argmin_9", "argmin"), ("ATI_equal_6", "eq6"), ("ATI_9_equal", "eq9"),
              ("ATI_9_equal_ci_lo", "lo"), ("ATI_9_equal_ci_hi", "hi")]))
    md.append("## LOO\n\n" + md_table([r for r in loo if r["metric"] == "RPS"], [("subset", "subset"), ("v_weak_def", "def"), ("n", "n"), ("MAE_ATI_cal", "ATI"),
              ("MAE_CONST_mean", "CONST_mean"), ("MAE_CONST_median_q", "CONST_med_q"), ("MAE_RHO_ols", "RHO"), ("MAE_ICC_ols", "ICC"),
              ("ratio_ATI_over_CONST_mean", "r_mean"), ("wins_ATI_vs_CONST_mean", "w_mean"), ("ratio_ATI_over_CONST_median_q", "r_med"), ("wins_ATI_vs_CONST_median_q", "w_med")]))
    md.append("## LOMFO folds\n\n" + md_table(meta["lomfo_folds"], [(k, k) for k in meta["lomfo_folds"][0].keys()]))
    (out_dir / "tables_for_results_md.md").write_text("\n".join(md), encoding="utf-8")

    for k in ("H12-ati-vs-naive", "H12-ati-vs-corr", "H12-loro-paired"):
        print(f"VERDICT {k}: {verdicts[k]['verdict_display']}")
    print("H12-ati9-coverage (descriptive):", verdicts["H12-ati9-coverage"]["ATI_9_min_ge"])
    print("SENSITIVITY host recompute:", sens)


if __name__ == "__main__":
    main()
