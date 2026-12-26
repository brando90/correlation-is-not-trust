"""Re-derive preference winners with explicit response strings, outside check.py."""
import csv
import gzip
import json
import os
from pathlib import Path

import pytest

HERE=Path(__file__).resolve().parents[1]


def test_frozen_census_and_cost():
    r=json.loads((HERE/'results/check.json').read_text())
    x=r['items']
    assert len(x)==len(set(v['id'] for v in x))==87
    assert [sum(v['group']==name for v in x) for name in ['joint_inv_pairs','control_pairs']]==[10,10]
    for arm in r['decision']:
        available=[v for v in x if v['orientation'] and v['original_error'][arm] is not None]
        keys=[v['id'] for v in available]
        cost=[]
        with next(HERE.parent.glob(f'31_*/results/choices_{arm}_exp31a_pw.csv')).open() as f:
            for row in csv.DictReader(f):
                if row['pair_id'] in keys and int(row['valid']):
                    desired=next(y['orientation'] for y in available if y['id']==row['pair_id'])
                    cost.append(int(row['picked_good'])==(desired==1))
        assert len(cost)==2*r['decision'][arm]['n']
        assert sum(cost)/len(cost)==pytest.approx(r['decision'][arm]['preference'][0])


@pytest.mark.skipif(not os.environ.get('HS2_DIR'),reason='requires public source files')
def test_independent_join():
    folder=Path(os.environ['HS2_DIR'])
    def load(k):
        with gzip.open(folder/f'{k}.jsonl.gz') as f:
            return list(map(json.loads,f))
    validation=load('validation')
    pref={x['prompt']:x for x in load('preference') if x['split']=='val'}
    score={(x['prompt'],x['response']):x['correctness'] for x in load('disagreements')}
    rows=json.loads((HERE/'results/check.json').read_text())['items']
    for record in rows:
        _,j,k=record['id'].split('_')
        hi,lo=validation[int(j)],validation[int(k)]
        assert hi['correctness']==4 and lo['correctness'] in (0,1)
        p=hi['prompt']
        assert p==lo['prompt']
        resp1,resp2=hi['response'],lo['response']
        a,b=score[p,resp1],score[p,resp2]
        assert sum(x>y for x in b for y in a)/(len(a)*len(b))==pytest.approx(record['cross_correctness'])
        if p not in pref:
            assert record['orientation'] is None
            continue
        v=pref[p]
        assert sorted([resp1,resp2])==sorted([v['response_1'],v['response_2']])
        def winner(level):
            if level==0:
                return 0
            text=v['response_1'] if level<0 else v['response_2']
            return 1 if text==resp2 else -1
        assert record['orientation']==winner(v['preference_strength'])
        indiv=[(winner(item['strength'])+1)/2 for item in v['all_preferences_unprocessed']]
        assert record['raw_preference']==pytest.approx(sum(indiv)/len(indiv))
