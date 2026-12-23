#!/usr/bin/env python3
"""Unit tests for Experiment 24 (non-Lean DICES-350 selection, power/MDE, and math-prm anatomy)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

EXP = Path(__file__).resolve().parents[1]
RES = EXP / "results"
sys.path.insert(0, str(EXP / "scripts"))
import run_24c_math_prm_inversion_anatomy as m24c


def test_fleiss_kappa_bounds():
    perfect = np.array([[1, 1, 1], [0, 0, 0], [1, 1, 1], [0, 0, 0]])
    assert abs(m24c.fleiss_kappa_binary(perfect) - 1.0) < 1e-9
    mixed = np.array([[1, 0, 1], [0, 1, 0], [1, 1, 0], [0, 0, 1]])
    k = m24c.fleiss_kappa_binary(mixed)
    assert -1.0 <= k <= 1.0


def test_outputs_present_and_valid():
    for fname in ("exp24a_dices_selection_and_decoding.json", "exp24b_power_dices_and_exp20e.json", "exp24c_math_prm_anatomy.json"):
        p = RES / fname
        assert p.is_file(), f"Missing {p}"
        d = json.loads(p.read_text(encoding="utf-8"))
        assert d["seed"] == 20261223

    d24a = json.loads((RES / "exp24a_dices_selection_and_decoding.json").read_text())
    assert "repeated-split ranges" in d24a["disjoint_selection"]["note"]
    assert d24a["disjoint_selection"]["R"] == 200
    for rule in ("RPS", "CE", "TVD", "CORR", "PROP_disjoint", "HUMAN+PROP", "RAND"):
        assert rule in d24a["disjoint_selection"]["rules"]

    d24b = json.loads((RES / "exp24b_power_dices_and_exp20e.json").read_text())
    for k in ("prereg_top2", "exp10_distinct_models", "executed_top2"):
        assert k in d24b["lean_exp20e_all_3_pairs"]
        assert d24b["lean_exp20e_all_3_pairs"][k]["n_needed_80pct_human_rps_plugin"] > 0

    d24c = json.loads((RES / "exp24c_math_prm_anatomy.json").read_text())
    assert d24c["n_pairs"] == 447
    assert sum(d24c["overlap"]["hist_0_to_7"]) == 447
    assert len(d24c["per_judge"]) == 7
    assert d24c["verdict_h24c_ensemble_nonzero"] in ("SUPPORTED", "FALSIFIED")

    for fig in ("fig1_24a_dices_selection_and_decoding.png", "fig2_24b_power_dices_and_exp20e.png", "fig3_24c_math_prm_anatomy.png"):
        assert (RES / fig).is_file() and (RES / fig).stat().st_size > 10_000
