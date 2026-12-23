"""Unit tests for Exp 25: Lean 4.18.0 formal impossibility proofs and quadratic-vs-linear scaling."""
import json
import shutil
import subprocess
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
LEAN_FILE = EXP / "lean" / "FormalImpossibility.lean"
SUMMARY = EXP / "results" / "exp25_scaling_summary.json"
LEAN_BIN = Path(shutil.which("lean") or (Path.home() / ".elan/bin/lean"))


def test_lean_formal_impossibility_compiles_zero_sorry():
    proc = subprocess.run([str(LEAN_BIN), str(LEAN_FILE)], capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert "sorryAx" not in proc.stdout
    assert "sorryAx" not in proc.stderr
    for thm in (
        "off_support_proper_score_blindness",
        "on_support_ceiling_bayes_violation",
        "ordinal_rps_excess_eq_sum_sq",
        "quadratic_vs_linear_separation",
        "thresholdRPSRule",
    ):
        assert thm in proc.stdout


def test_exp25_scaling_summary_verified():
    data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert data["verdict_H25_lean"] == "SUPPORTED"
    assert data["verdict_H25_scaling"] == "SUPPORTED"
    assert data["all_large_v_satisfy_rps_lt_v"] is True
    assert data["min_power_ratio"] >= 2.0
