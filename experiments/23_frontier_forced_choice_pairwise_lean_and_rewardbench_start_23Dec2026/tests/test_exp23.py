#!/usr/bin/env python3
"""Unit tests for Experiment 23 (single-pass prompt builder, parser, and schema)."""
from __future__ import annotations

import sys
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXP / "scripts"))
import run_exp23_frontier_pairwise as m23


def test_single_pass_fill_preserves_braces():
    pr = {
        "set": "rb",
        "ctx": "Solve for {a} and {b} in LaTeX \\frac{a}{b}.",
        "good": "Correct answer uses {b} directly.",
        "bad": "Wrong answer uses {a} directly.",
    }
    p_gf = m23.prompt_for(pr, "good_first")
    assert "Solve for {a} and {b}" in p_gf
    assert "Correct answer uses {b} directly." in p_gf
    assert "Wrong answer uses {a} directly." in p_gf
    # Ensure no chained substitution duplicated bad into good or ctx
    assert p_gf.count("Wrong answer uses {a} directly.") == 1
    assert p_gf.count("Correct answer uses {b} directly.") == 1


def test_parse_choice():
    assert m23.parse_choice('{"choice": "A"}') == "A"
    assert m23.parse_choice('{"result": "{\\"choice\\": \\"B\\"}"}') == "B"
    assert m23.parse_choice('<think>maybe A</think>{"choice": "B"}') == "B"
