#!/usr/bin/env python3
"""Unit tests for Experiment 22 (2x2 Rubric x Aggregation factorial & unnamed-defect transfer)."""
from __future__ import annotations

import json
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
RES = EXP / "results"


def test_exp22_summary_and_rot0_parity():
    p = RES / "summary_exp22.json"
    assert p.is_file(), f"Missing {p}"
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["seed"] == 20261223
    for arm in ("astra_codex", "opus55_claude", "qwen36_27b"):
        m = d["models"][arm]
        assert m["rot0_parity"]["exact_1to1_parity"] is True
        assert m["rot0_parity"]["n_rows"] == 414
        for cname in ("H1_SINGLE", "ENTAIL_SINGLE_rot0", "ENTAIL_SINGLE_rot1", "ENTAIL_SINGLE_rot2", "ENTAIL_MED3"):
            assert cname in m["cells"]
            assert m["cells"][cname]["n_rows"] == 414
    assert (RES / "fig1_22a_rubric_vs_agg_2x2.png").is_file()
