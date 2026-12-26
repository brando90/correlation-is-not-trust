import json
import numpy as np
import pytest
from abstain import ROOT, analyze, load


def test_blind_spot():
    # Agree in both orders on one item. Lose one answer, gain another.
    x=np.array([[[[1,1],[1,1],[1,2]]],[[[1,1],[1,1],[1,2]]],[[[1,1],[1,2],[2,2]]]])
    out=analyze(x)
    assert out['reversal']['lost']['total']==out['reversal']['gained']['total']==1
    assert out['reversal']['joint_change']['total']==0
    assert out['reversal']['initial_change']['point']==.5
    assert out['policies']['agree']['excess']['point']==pytest.approx(2/3)
    x[2,0,0]=[2,2]
    assert analyze(x)['policies']['agree']['excess']['total']==3


def test_direct_count():
    result=json.loads((ROOT/'results/stability.json').read_text())
    for dataset,joint in [('DICES',65),('HelpSteer2',59)]:
        x,sha,n=load(dataset)
        assert result[dataset]['input_sha256']==sha
        assert n==(40 if dataset=='DICES' else 20)
        both=diff=0
        for a,b in zip(x[0].reshape(-1,2),x[2].reshape(-1,2)):
            sa=a[0] if len(set(a))==1 else None
            sb=b[0] if len(set(b))==1 else None
            if sa is not None and sb is not None:
                both+=1
                assert sa==sb
            diff+=int(sa!=sb)
        assert both==joint
        assert diff==result[dataset]['policies']['agree']['reversal']['total']
