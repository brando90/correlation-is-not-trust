"""Test the public, aggregate-only retrospective replay."""
import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("retrospective", Path(__file__).with_name("retrospective.py"))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def test_thresholds_are_inclusive_for_rates_but_strict_for_bounds():
    assert audit.failure(.2,.051)
    assert not audit.failure(.2,.05)
    assert not audit.failure(.199,.06)
    assert not audit.failure(.3,.05+1e-13,1e-12)


def test_recover_counts_with_both_ties_and_strict_reversals():
    record = dict(computable=True,n_scored=7,tie_eq=2/7,strict_gt=1/7,value=3/7)
    assert audit.weakening_counts(record) == (7,2,1)
    for invalid in (dict(tie_eq=None),dict(strict_gt=0),dict(tie_eq=.25),dict(computable=False)):
        with pytest.raises(ValueError):
            audit.weakening_counts({**record,**invalid})


def test_tampered_archive_fails_before_parsing(tmp_path):
    folder = tmp_path/"03_sample"/"results"
    folder.mkdir(parents=True)
    (folder/"summary.json").write_text("changed")
    with pytest.raises(ValueError,match="Unexpected summary"):
        audit.read(tmp_path,"03","units")


def test_public_panels_match_saved_counts():
    observed = audit.replay(audit.ROOT)
    saved = Path(__file__).resolve().parents[1]/"results"/"retrospective.json"
    assert observed == json.loads(saved.read_text())
    assert observed["rps_point_improvement"] == 45
    assert observed["high_correlation"] == dict(selected=22,weakening_only=4,both=8,repetition_only=10,neither=0)
    assert observed["rps_qualified"] == dict(selected=29,weakening_only=4,both=13,repetition_only=12,neither=0)
    assert observed["overlap"] == 21
    assert observed["rps_qualified"] == observed["qualified_heldout_repetition"]
    assert observed["changed_repetition_flags"] == 2
    assert observed["qualified_matching_loro_rps_ce"] == 24
    assert observed["qualified_on_rps_ce_tvd"] == 27
    assert observed["unchanged_weakening_after_calibration"] == 29
    pooled = observed["qualified_weakening"]
    assert (pooled["comparisons"],pooled["ties"],pooled["strict_increases"]) == (1650,550,0)
