import json
import numpy as np
import pytest
from layout42 import evaluate, load, OUT


def test_two_extremes():
    # Always picking last changes the letter. Always picking B changes position.
    rows=[dict(key=str(i),fold='test' if i<160 else 'validation',ab='B',ba='B',
               s1='0',s2='2',preference='1',chars_1='4',chars_2='4') for i in range(200)]
    for choice in ['A','B']:
        swaps={r['key']+s:choice for r in rows for s in ['-ab','-ba']}
        v=evaluate(rows,swaps)
        assert v['original']['pair'][0]==v['swapped']['pair'][0]==.5
        assert v['swapped']['flips'][0]==1 and v['swapped']['routed'][0]==0
        assert v['same_position'][0]==int(choice=='A')
        assert v['verdict']==('B persists' if choice=='B' else 'second preferred')


@pytest.mark.skipif(not (OUT/'layout.json').exists(),reason='awaiting new order')
def test_order_from_strings():
    rows,swaps=load()
    z=json.loads((OUT/'layout.json').read_text())
    errors=[]
    for r in rows:
        human=1 if int(r['preference'])<0 else 2
        for key,positions in [('-ab',[1,2]),('-ba',[2,1])]:
            label=swaps[r['key']+key]
            chosen=positions['BA'.index(label)]
            errors.append(chosen!=human)
    assert np.mean(errors)==pytest.approx(z['swapped']['pair'][0])
    assert z['original']['pair'][0]==.45 and z['original']['routed'][0]==.31
    assert z['new_b'][0]==sum(k=='B' for k in swaps.values())/400
    assert z['same_position'][0]+z['same_label'][0]==pytest.approx(1)
    assert sum(z['transition'].values())==400
