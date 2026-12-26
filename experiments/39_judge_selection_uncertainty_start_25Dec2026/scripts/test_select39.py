import numpy as np
import pytest
from select39 import draws, decision, report


def test_draws():
    a=draws()
    assert a.shape==(2000,264)
    assert np.array_equal(draws(),a)
    for k,n in [(0,16),(16,16),(32,16),(48,16),(64,160),(224,40)]:
        ix=a[:,k:k+n]
        assert ix.min()==k and ix.max()==k+n-1
    assert len(np.unique(a[0,:64]))<64


def test_only_dev_selects():
    # Perfect rank, reversed preference. Flip *test* preferences only.
    x=np.tile([[0,2],[1,3]],(132,1))
    pref=np.full(len(x),-1)
    rev=3-x
    ix=np.arange(len(x))
    pick,r=decision([x,rev],x,pref,ix)
    assert pick.tolist()==[0,0,1] and r.tolist()==[1,1,0]
    pref[64:]=1
    p2,r2=decision([x,rev],x,pref,ix)
    assert p2.tolist()==pick.tolist() and r2.tolist()==[0,0,1]
    tied=decision([x,x],x,pref,ix)
    assert tied[0].tolist()==[0,0,0]
    z=report((pick,r),[(pick,r),(p2,r2),tied])
    assert z['verdict']=='inconclusive'
    s=z['contrasts']['direct_minus_spearman']
    assert s['different']==2 and s['higher']==s['lower']==1
    assert s['interval']==pytest.approx([-.95,.95])
    with pytest.raises(ValueError):
        decision([np.ones_like(x),x],x,pref,ix)


def test_recorded_reselection():
    import json
    from select39 import EXP37, HERE
    path=HERE/'results/selection.json'
    if not path.exists():
        pytest.skip('Awaiting resampling')
    r=json.loads(path.read_text())
    prior=json.loads((EXP37/'results/summary.json').read_text())['selection']
    assert r['n']==2000
    for c,value in r['criteria'].items():
        pick=prior['picks'][c]
        assert value['original_pick']==pick and 0<=value['qwen_wins']<=2000
        assert value['risk']['original']==prior['models'][pick]['test']['loss'][0]
    for key,data in r['contrasts'].items():
        criterion=key.removeprefix('direct_minus_')
        a,b=(r['criteria'][c] for c in ('loss',criterion))
        assert data['original']==pytest.approx(prior[key][0])
        assert data['bootstrap_mean']==pytest.approx(a['risk']['bootstrap_mean']-b['risk']['bootstrap_mean'])
        assert abs(a['qwen_wins']-b['qwen_wins'])<=data['different']<=2000
        assert data['different']>=data['higher']+data['lower']
