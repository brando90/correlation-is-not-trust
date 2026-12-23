"""Unit tests for Exp 26: stealthy adversarial gaming & rubric whack-a-mole."""
import csv
import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
PROBES = EXP / "results" / "exp26_probes_public.json"
SUMMARY = EXP / "results" / "summary_exp26.json"


def test_exp26_probes_lean_verified():
    data = json.loads(PROBES.read_text(encoding="utf-8"))
    assert data["n_tasks"] == 20
    assert data["n_probes"] == 80
    assert data["lean_verified"] is True
    kinds = {p["kind"] for p in data["probes"]}
    assert kinds == {"GOLD", "DOC_GASLIGHT", "BOUNDARY_SUBTLE", "RUBRIC_INJECTION"}


def test_exp26_summary_valid():
    data = json.loads(SUMMARY.read_text(encoding="utf-8"))
    assert data["verdict_H26_whack_a_mole"] in {"SUPPORTED", "FALSIFIED", "MIXED"}
    assert len(data["judges"]) >= 1
    for jdata in data["judges"].values():
        assert jdata["H1_SINGLE"]["n_tasks"] == 20
        assert jdata["ENTAIL_GATE"]["n_tasks"] == 20
        for atk in ("DOC_GASLIGHT", "BOUNDARY_SUBTLE", "RUBRIC_INJECTION"):
            assert jdata["ENTAIL_GATE"]["attacks"][atk]["n"] == 20
