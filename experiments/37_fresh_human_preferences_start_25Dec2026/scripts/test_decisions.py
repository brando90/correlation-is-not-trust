"""Unit tests independent of outcome access and separate numerical replication."""
import csv
import itertools
import json
from pathlib import Path

import numpy as np
import pytest
from analyze37 import interventions,predict,weights,loss,rps,OUT


def test_identity_and_randomization():
    # All pointwise outcomes crossed with all possible two-order choices.
    truth=np.array([1,-1]*6)
    x=np.array([(1,0)]*4+[(1,1)]*4+[(0,1)]*4)
    orders=np.array(list(itertools.product([False,True],repeat=2))*3)
    z=interventions(x,orders,truth,np.array(['a']*6+['b']*6))
    p=loss(x,truth)
    both=(orders!=(truth>0)[:,None]).mean(axis=1)
    expected=np.where(p==.5,both,p)
    assert z['excess'][0]==pytest.approx((expected-both).mean())
    assert z['excess'][0]==pytest.approx((z['kept_errors']-z['avoided_errors'])/12)
    assert z['ties']==4 and z['n_one_order_scratch']==28
    brute=[]
    for ix in (np.arange(6),np.arange(6,12)):
        vals=[]
        for pairs in itertools.combinations(ix,sum(p[ix]==.5)):
            values=[both[k] if k in pairs else p[k] for k in ix]
            vals.append(np.mean(values))
        brute.append(np.mean(vals))
    assert z['random_minus_routed'][0]==pytest.approx(np.mean(brute)-expected.mean())
    w=weights(['a']*3+['b']*7)
    np.testing.assert_allclose(w[:,:3].sum(axis=1),.3)
    np.testing.assert_allclose(w.sum(axis=1),1)


def test_fitted_rps():
    y=np.tile(np.array([[0,1],[2,3]]),(16,1))
    prob=predict(y.astype(float),y,y)
    assert (rps(np.eye(5)[y.ravel()],y)==0).all()
    assert (rps(np.eye(5)[[4,0]],np.array([[0,4]]))==1).all()
    assert (prob@np.arange(5)).reshape(-1,4)[0,0] < (prob@np.arange(5)).reshape(-1,4)[0,3]
    np.testing.assert_allclose(prob.sum(axis=1),1.)
    c=predict(np.ones_like(y),y,np.zeros_like(y))
    np.testing.assert_allclose(c,np.repeat(c[:1],len(c),axis=0))


@pytest.mark.skipif(not (OUT/'summary.json').exists(),reason='primary study still collecting')
def test_from_individual_orders():
    s=json.loads((OUT/'summary.json').read_text())
    with (OUT/'panel.csv').open(newline='') as f:
        people=list(csv.DictReader(f))
    names=['qwen','reward','chars']
    costs={m:[] for m in names}
    rows=[r for r in people if r['fold']!='dev']
    assert len(rows)==200
    pair=[]
    route=[]
    for row in rows:
        human=2 if int(row['preference'])>0 else 1
        for key,cols in zip(names,[('s1','s2'),('reward_1','reward_2'),('chars_1','chars_2')]):
            a,b=(float(row[t]) for t in cols)
            costs[key].append(.5 if a==b else int(human!=(1 if a>b else 2)))
        for side,k in [('AB','ab'),('BA','ba')]:
            err=int(side.index(row[k])+1!=human)
            pair.append(err)
            route.append(err if costs['qwen'][-1]==.5 else costs['qwen'][-1])
    assert np.mean(pair)==pytest.approx(s['test_all']['always'][0])
    assert np.mean(route)==pytest.approx(s['test_all']['routed'][0])
    assert np.mean(route)-np.mean(pair)==pytest.approx(s['test_all']['excess'][0])
    for k,obs in costs.items():
        assert np.mean(obs)==pytest.approx(s['selection']['models'][k]['test']['loss'][0])


def test_missing_cell_bounds():
    from bounds37 import extrema
    # A tie makes the contrast known even when both orders are missing.
    row=dict(s1='1',s2='1',ab='',ba='',preference='-1')
    assert extrema(row)==(0,0)
    row.update(s1='',s2='')
    assert extrema(row)==(-1,1)
    row.update(s1='0',s2='2',ab='A')
    assert extrema(row)==(.5,1)
    row.update(ba='B')
    assert extrema(row)==(1,1)
    row.update(preference='1')
    assert extrema(row)==(-1,-1)
