"""Synthetic tests for the post hoc fallback and planned-batch diagnostics."""
import importlib.util
import itertools
from pathlib import Path

import numpy as np
import pytest


def load(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


a = load("audit45")
b = load("audit_batches")


def test_uniform_random_ties_against_all_subsets():
    # Human ballots for the higher-rated response, lower-rated response, and indifference.
    x = dict(votes_hi=[1,1,0,0], votes_lo=[0,1,1,2], votes_tie=[0,0,1,0],
             chars_hi=[4,6,5,5], chars_lo=[7,6,4,7],
             score_hi=[2,4,3,4], score_lo=[2,4,4,3],
             ordinary_hi_first=[0,1,0,1], ordinary_lo_first=[0,0,1,1])
    x = {k:np.array(v)[:,None] for k,v in x.items()}
    order = [[0,1,2,3],[1,1,0,2],[0,0,0,0],[1,3,3,3]]
    counts = np.array([np.bincount(indices,minlength=4) for indices in order])
    out = a.policies(x,"ordinary",counts)
    # Explicit per-prompt losses. Compare all subsets of resampled occurrences.
    S = [.5,.5,.25,1.]
    F = [1.,.5,.25,1.]
    C = [0.,.5,.5,0.]
    for j, indices in enumerate(order):
        ties = [i for i,t in enumerate(indices) if t in (0,1)]
        def cost(selected, fallback):
            return np.mean([C[t] if i in selected else fallback[t] for i,t in enumerate(indices)])
        for name, fallback in (("U_S",S),("U_F",F)):
            alt = np.mean([cost(sel,fallback) for sel in itertools.combinations(range(4),len(ties))])
            assert out[name][j,0] == pytest.approx(alt)
            assert out[name+"_minus_T"][j,0] == pytest.approx(alt-cost(ties,S))
        assert out["length_error_on_ties"][j,0] == pytest.approx(np.mean([F[indices[i]] for i in ties]))


def test_batch_boundaries_and_repeated_prompt():
    rows = [dict(key=k,n=n) for k,n in zip("abcbde", [1,1,2,2,3,4])]
    assert b.shapes(rows,7) == [(3,2)]*3 + [(2,3)]*2 + [(1,4)]
    assert b.shapes([dict(key=i,n=9) for i in range(17)], 900) == [(16,9)]*16 + [(1,9)]
    assert b.shapes([dict(key=k,n=2) for k in "aa"],7) == [(1,2)]*2


def test_margin_invariance_and_letter_decoding():
    data = {}
    for key in ("x","y"):
        data[key,"000"] = dict(shape=(3,6),logits=[3,2])
        data[key,"010"] = dict(shape=(3,6),logits=[2,1] if key=="x" else [1,2])
    data["x","rep"] = dict(shape=(3,8),logits=[4,3])
    data["y","rep"] = dict(shape=(2,6),logits=[1,2])
    repeat = b.repeat_stats(data,["x","y"],False)
    assert repeat["same_batch_size"]["any_logit_change"] == 1
    assert repeat["same_batch_size"]["max_margin_change"] == 0
    assert repeat["different_batch_size"]["switches"] == 1
    labels = b.label_stats(data,["x","y"],48,np.array([[2,0],[1,1],[0,2]]))
    assert labels["same_shape"]["switches"] == 1 and labels["same_shape"]["edges"] == 2
    assert labels["same_shape"]["rate"] == pytest.approx([.5,.025,.975])


def test_modal_tie_softmax_expected_digit_and_oriented_margin():
    rows = [dict(key="k",gold="2",chars_1="9",chars_2="2")]
    cells = {"s1":[0,0,0,6,0],"s2":[0,0,0,6,5],"000":[0,4],"010":[0,4],"100":[0,2]}
    stats, hist = b.metrics({("k",c):dict(logits=v) for c,v in cells.items()},rows,48)
    assert hist[3] == 2 and stats["modal"][0] == .5
    assert stats["expected_digit"][0] == stats["margin"][0] == 0
    assert stats["error_010_minus_000"][0] == 1


def test_interface_parse_and_input_identity():
    old = {("k",c):dict(logits=[1.5,0.],sha=c,n=9) for c in b.CHOICES}
    new = {("k",c):dict(decision="B" if c=="010" else "?",sha=c,n=9) for c in b.CHOICES}
    x = b.interfaces(old,new,["k"])
    assert x["parsed"]==1 and x["a_to_b"]["abs_margin_ge_1_5"] == 1
    new["k","000"]["n"] += 1
    with pytest.raises(ValueError,match="Input mismatch"):
        b.interfaces(old,new,["k"])


def test_whole_prompt_panel_not_independent_judges():
    stats = {name:dict(error=np.array([i, 2-i],float)) for i,name in enumerate(b.MODELS)}
    summary = b.summarize(stats, np.array([[2,0],[1,1],[0,2]]))
    assert summary["panel"]["error"] == [1.,1.,1.]
    assert summary["qwen"]["error"] == pytest.approx([1.,.05,1.95])
