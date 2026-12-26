"""Synthetic cases only. These tests never open experiment outcomes."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("verify50", Path(__file__).with_name("verify50.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)

ROW = dict(key="x",gold="2",chars_1="2",chars_2="9")


def example():
    records = {}
    for c in v.CELLS:
        single = c in ("s1","s2")
        entry = dict(key="x",cell=c,sha=v.digest(("000" if c=="rep" else c).encode()),
                     n=3 if single else 7,generated=0 if single else 2,
                     logits=[0,0,0,3,int(c=="s2")] if single else [2,1],
                     verdict=None if single else "A")
        records[c] = entry
    return records


def test_literal_mapping():
    assert [v.identity(c,"A") for c in v.PAIRS] == [1,1,2,2,2,2,1,1]
    assert [v.identity(c,"B") for c in v.PAIRS] == [2,2,1,1,1,1,2,2]
    assert v.identity("rep","B")==2 and v.identity("101",None) is None


def test_consistent_answer_identity_and_unanimous_override():
    tab = example()
    for c,letter in zip((*v.PAIRS,"rep"),"BBAAAABBB"):
        tab[c].update(logits=[0,3] if letter=="B" else [1,0],verdict=letter)
    result = v.dialogue(dict(ROW,chars_1="100"),tab)
    for k in ("single","margin","length_vote","expected","margin_instability","single_switch",
              "generated_switch","generated_repeat","generated_switch_minus_repeat"):
        np.testing.assert_array_equal(result[k],[0,0])
    assert result["input_tokens_single"][0]==7
    assert result["input_tokens_expected"][0]==6
    assert result["input_tokens_margin_or_vote"][0]==14


def test_tied_restricted_logits_choose_a_and_zero_sums_count_once():
    tab = example()
    for c in (*v.PAIRS,"rep"):
        tab[c]["logits"]=[1,1]
    result = v.dialogue(ROW,tab)
    for k in ("single_switch","either_sum_zero","margin_instability"):
        assert result[k] == (1.,1.)
    for k in ("strict_opposite","single_switch_minus_margin_instability","length_vote","expected"):
        assert result[k] == (0.,0.)
    assert result["margin"] == (.5,.5)
    assert result["length_vote_minus_margin"] == (-.5,-.5)
    assert result["expected_minus_margin"] == (-.5,-.5)


def test_strict_field_reversal_and_indeterminate_sum():
    tab = example()
    # Instruction 0 yields opposite nonzero winners. Instruction 1 ties under
    # fields AB, with response 2 winning under BA. Gold is response 2.
    for c in ("000","010","011"):
        tab[c]["logits"]=[4,0]
    result = v.dialogue(ROW, tab)
    assert result["strict_opposite"] == (.5,.5)
    assert result["either_sum_zero"] == (.5,.5)
    assert result["margin_instability"] == (1.,1.)
    assert result["margin"] == (.375,.375)
    assert result["posthoc_best_field_error"] == (0.,0.)
    assert result["posthoc_worst_field_error"] == (.75,.75)
    assert result["posthoc_expected_minus_worst_field"] == (-.75,-.75)


def test_unknowns_are_not_deleted_and_repeat_bound_is_subtracted_backwards():
    tab = example()
    tab["000"]["verdict"] = None
    result = v.dialogue(ROW,tab)
    np.testing.assert_array_equal(result["generated_switch"],[.75,1])
    assert result["generated_repeat"]==(0.,1.)
    assert result["generated_switch_minus_repeat"]==(-.25,1.)
    for c in v.PAIRS:
        tab[c]["verdict"] = None
    assert v.dialogue(ROW,tab)["generated_switch_minus_repeat"]==(-1.,1.)


def test_paired_resampling_and_strict_thresholds():
    tab = example()
    records = []
    for c in ("000","001","010","101","rep"):
        tab[c]["verdict"]=None
        records.append(v.dialogue(ROW,tab))
    outcome = v.summarize(records, draws=521)
    idx = np.random.default_rng(2026122651).integers(5,size=(521,5))
    for k in v.PRIMARY:
        vals = np.array([r[k] for r in records])[idx].mean(1)
        expected = [np.percentile(vals[:,0],.625),np.percentile(vals[:,1],99.375)]
        np.testing.assert_allclose(outcome["metrics"][k]["simultaneous95"],expected)
    assert v.verdict([.1,.2],.1)==v.verdict([0.,.1],.1)=="unresolved"
    assert v.verdict([.11,.2],.1)=="supported"
    assert v.verdict([-.01,.09],.1)=="contradicted"


def test_joint_verdict_requires_every_threshold():
    record = {k:(.25,.25) for k in v.PRIMARY}
    assert v.summarize([record],draws=10)["margin_claim"]=="supported"
    record["expected_minus_margin"]=(0.,0.)
    assert v.summarize([record],draws=10)["margin_claim"]=="unresolved"
    record["length_vote_minus_margin"]=(-.1,-.1)
    report=v.summarize([record],draws=10)
    assert report["margin_claim"]=="contradicted" and report["generated_claim"]=="supported"


def test_no_verdict_on_incomplete_or_corrupted_records():
    tab = example()
    rows = list(reversed(list(tab.values())))
    assert v.index_records(rows,["x"]) == {"x":tab}
    for invalid in (rows[:-1],rows+[rows[0]]):
        with pytest.raises(ValueError):
            v.index_records(invalid,["x"])
    for c,malformed in (("000",dict(verdict="?")),("001",dict(generated=17)),("rep",dict(n=8)),
                        ("s2",dict(logits=[0,1])),("011",dict(logits=[0,float("nan")]))):
        with pytest.raises(ValueError):
            v.index_records([{**r,**malformed} if r["cell"]==c else r for r in rows],["x"])
