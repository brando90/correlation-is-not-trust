"""Synthetic tests for the independent primary replay. No experiment journals."""
import importlib.util
import itertools
from pathlib import Path

import numpy as np
import pytest

spec = importlib.util.spec_from_file_location("verify52",Path(__file__).with_name("verify52.py"))
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)


def test_calibration_agrees_with_independent_synthetic_reference():
    # CDF from the 44 protocol's SLSQP fit on the artificial four-level ladder.
    x = np.tile(np.arange(4),32)
    reference = [[.874884176,.989478132,.999209922],[.252693942,.819738166,.983911661],
                 [.016088311,.180262089,.747305728],[.000790076,.010521886,.125115633],
                 [.000038234,.000513951,.006867931]]
    test = np.arange(5)
    fitted = v.calibrated_cdf(x,x,test)
    np.testing.assert_allclose(fitted,reference,rtol=0,atol=2e-6)
    assert (np.diff(fitted,axis=0)<0).all() and (np.diff(fitted,axis=1)>0).all()
    np.testing.assert_allclose(v.calibrated_cdf(31*x+45,x,31*test+45),fitted,atol=1e-7)


def test_nonnegative_slope_and_three_threshold_normalization():
    x = np.tile(np.arange(4),32)
    flat = v.calibrated_cdf(np.ones(128),x,np.arange(4))
    reverse = v.calibrated_cdf(3-x,x,np.arange(4))
    np.testing.assert_allclose(reverse,flat,atol=1e-7)
    y = np.r_[x,0,1,2,3]
    constant, _, _ = v.losses(y,y,y)
    # Uniform empirical development distribution. For y=0 the squared
    # threshold errors are (9,4,1)/16 and for y=1 they are (1,4,1)/16.
    np.testing.assert_allclose(constant,[20/96,20/96])


def test_unknowns_and_label_orientation_exhaustive():
    # Derive selected answers from the layout, independently of letter equality.
    for letters in itertools.product(("A","B",None),repeat=9):
        tab = dict(zip(v.CELLS,letters))
        answers = [None if x is None else first if x=="A" else 3-first
                   for x,first in zip(letters,(1,1,2,2,2,2,1,1,1))]
        edges = [(answers[i],answers[i+2]) for i in (0,1,4,5)]
        lower = sum(a!=b and None not in (a,b) for a,b in edges)/4
        upper = sum(a!=b or None in (a,b) for a,b in edges)/4
        repeat = (answers[0],answers[-1])
        diff = repeat[0] != repeat[1]
        assert v.switches(tab)==(lower-int(diff or None in repeat),upper-int(diff and None not in repeat))


def test_bootstrap_endpoints_keep_unknowns_and_whole_prompts():
    calls = [dict(zip(v.CELLS,s)) for s in ("AAAAAAAAA","AABBBBAAA","ABABABABB","BBAAAABBA")]
    calls[2]["000"] = None
    calls[3]["111"] = None
    x = np.array([.3,.4,.1,.2])
    length = np.array([.2,.1,.3,.4])
    model = np.array([.1,.2,.3,.4])
    result = v.summarize(x,length,model,calls,draws=501)
    indices = np.random.default_rng(2026122652).integers(4,size=(501,4))
    for k,points in zip(v.PRIMARY, [np.column_stack([x-model]*2),np.column_stack([length-model]*2),
                                  np.array([v.switches(c) for c in calls])]):
        means = points[indices].mean(1)
        ci = [np.percentile(means[:,0],2.5/3),np.percentile(means[:,1],100-2.5/3)]
        np.testing.assert_allclose(result["primary"][k]["simultaneous95"],ci,atol=1e-12)
        np.testing.assert_allclose(result["primary"][k]["bounds"],points.mean(0),atol=1e-12)


def test_joint_strict_thresholds():
    bounds = {k:[.11,.30] for k in v.PRIMARY}
    assert v.verdict(bounds)=="SUPPORTED"
    for k,cut in v.PRIMARY.items():
        assert v.verdict({**bounds,k:[cut,cut]})=="UNRESOLVED"
        assert v.verdict({**bounds,k:[cut-.03,cut-.01]})=="CONTRADICTED"


def test_integrity_and_complete_split():
    logs = []
    for key in ("dev","test"):
        for c in ("s1","s2") if key=="dev" else ("s1","s2",*v.CELLS):
            address = key+("000" if c=="rep" else c)
            logs.append(dict(key=key,cell=c,sha=v.digest(address.encode()),n=5,
                             logits=[1]* (5 if c.startswith("s") else 2),
                             generated=0 if c.startswith("s") else 16,verdict=None))
    def read(rows):
        return v.journal(rows, ["dev","test"], ["test"])
    assert len(read(reversed(logs))["test"])==11
    assert v.plan_digest(read(logs)) == v.plan_digest(read(reversed(logs)))
    assert v.plan_digest(read(logs)) != v.plan_digest(read([{**logs[0],"n":9}]+logs[1:]))
    for bad in [logs+[logs[0]],logs[:-1],logs+[{**logs[-1],"key":"dev"}]]:
        with pytest.raises(ValueError):
            read(bad)
    for change in (dict(verdict="?"),dict(generated=17),dict(n=6),dict(logits=[np.nan,1])):
        with pytest.raises(ValueError):
            read(logs[:-1]+[{**logs[-1],**change}])
