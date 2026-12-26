import numpy as np
import pytest
from analyze import pt, choices, compare, weights, cal
from policy import evaluate


def pair(a,b):
    return [dict(pair_id="k", order=o, choice=c, picked_good=g) for o,c,g in
            [("good_first",a,int(a=="A")), ("bad_first",b,int(b=="B"))]]


def test_loss():
    assert [pt(5,x) for x in (4,5,6)] == [0,.5,1]
    assert [choices(pair(*s))["k"] for s in ("AB","AA","BB","BA")] == [0,.5,.5,1]
    assert choices(pair("A","B")[:1]) == {}
    assert choices([dict(r,valid=0) for r in pair("A","A")]) == {}
    with pytest.raises(ValueError):
        choices(pair("A","B")*2)
    with pytest.raises(AssertionError):
        choices([dict(r,picked_good=0) for r in pair("A","B")])


def test_group_weights_and_bounds():
    w = weights([1,1,2])
    np.testing.assert_allclose(w[:,0], w[:,1])
    np.testing.assert_allclose(w.sum(axis=1),1)
    v = compare({"a":1,"b":0},{"a":0},{"a","b"})
    assert v["full_bounds"] == [0,.5] and v["matched"] == 1


def test_oracle_and_selection():
    y = np.arange(5)
    np.testing.assert_allclose(cal.item_rps(np.eye(5), y), 0)
    assert cal.item_rps(np.eye(5)[[0]], np.array([4]))[0] == 1
    assert cal.item_rps(np.eye(5)[[3]], np.array([4]))[0] == .25
    v = evaluate({1:.5,2:0,3:1}, {1:0,2:1,3:0})
    assert v["new"]["loss"][0] == 1/3 and v["calls_if_routed"] == 2
