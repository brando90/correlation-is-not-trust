import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import agreement52 as ag
sys.path.pop(0)


def test_group():
    rows = ag.analysis.labels()[64:]
    assert sum(map(ag.group,rows)) == 63
    row = next(row for row in rows if ag.group(row))
    assert not ag.group(dict(row, votes_tie=1))
    assert not ag.group(dict(row, helpfulness_1=row["helpfulness_2"]))
    with pytest.raises(ValueError):
        ag.group(dict(row,votes_1=row["votes_2"],votes_2=row["votes_1"]))


def test_response_identity():
    x = np.array([list("AABBBBAAA"),list("AAAAAAAAA"),[None]*9, list("AABBBBAAB")],dtype=object)
    v = ag.measurements(x,np.ones(4,dtype=int))
    np.testing.assert_equal(v["excess"], [[0,0],[1,1],[-1,1],[-1,-1]])
    np.testing.assert_equal(v["error"], [[0,0],[.5,.5],[0,1],[0,0]])


def test_strata(monkeypatch):
    monkeypatch.setattr(ag,"DRAWS",100)
    rows = ag.analysis.labels()[64:]
    def stable(row):
        return "BBAAAABBB" if int(row["preference_strength"])>0 else "AABBBBAAA"
    x = np.array([list("AAAAAAAAA" if ag.group(row) else stable(row)) for row in rows])
    d = ag.summarize(rows,x)
    assert d["excess_strong_minus_other"]["marginal95"]==[1.,1.]
    assert d["groups"]["strong"]["metrics"]["label"]["counts"]==[252,252]
    assert d["groups"]["other"]["metrics"]["error"]["counts"]==[0,0]
