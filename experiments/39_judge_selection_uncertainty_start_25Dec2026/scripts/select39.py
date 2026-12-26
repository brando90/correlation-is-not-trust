"""Joint development and test sensitivity for the two fixed score functions."""
import csv
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
from scipy.stats import spearmanr

HERE=Path(__file__).resolve().parents[1]
EXP37=next(HERE.parent.glob('37_*'))
sys.path.insert(0,str(EXP37/'scripts'))
from analyze37 import predict, rps, loss

CRITERIA=['spearman','rps','loss']
MODELS=['qwen','reward']
B=2000
SEED=2026122539


def draws(n=B):
    rng=np.random.default_rng(SEED)
    groups=[]
    offset=0
    for size in [16,16,16,16,160,40]:
        groups.append(offset+rng.integers(size,size=(n,size)))
        offset+=size
    return np.column_stack(groups)


def pick_one(x,y,preference):
    """All input arrays consist only of development pairs, in four folds."""
    assert x.shape==y.shape==(64,2)
    if np.ptp(x)==0 or np.ptp(y)==0:
        raise ValueError("Undefined development correlation")
    rho=float(spearmanr(x.ravel(),y.ravel()).statistic)
    if not np.isfinite(rho):
        raise ValueError('Undefined development correlation')
    score=np.zeros(64)
    for ids in np.split(np.arange(64),4):
        train=~np.isin(np.arange(64),ids)
        score[ids]=rps(predict(x[train],y[train],x[ids]),y[ids])
    return [-rho,score.mean(),loss(x,preference).mean()]


def decision(scores,y,pref,ids):
    d=ids[:64]
    t=ids[64:]
    assert d.max()<64<=t.min() and len(t)==200
    criteria=np.array([pick_one(x[d],y[d],pref[d]) for x in scores])
    chosen=criteria.argmin(axis=0)
    test_err=np.array([loss(x[t],pref[t]).mean() for x in scores])
    return chosen,test_err[chosen]


def report(original,ex):
    picks=np.array([v[0] for v in ex])
    risks=np.array([v[1] for v in ex])
    assert risks.shape==picks.shape==(len(ex),3)
    output=dict(seed=SEED,n=len(ex),criteria={},contrasts={})
    def stats(theta,draw):
        lo,hi=np.quantile(draw,[.025,.975])
        return dict(original=float(theta),bootstrap_mean=float(draw.mean()),interval=[float(lo),float(hi)])
    for j,c in enumerate(CRITERIA):
        output['criteria'][c]=dict(original_pick=MODELS[original[0][j]],
            qwen_wins=int((picks[:,j]==0).sum()),risk=stats(original[1][j],risks[:,j]))
        if j==2:
            continue
        key='direct_minus_'+c
        diff=risks[:,2]-risks[:,j]
        row=stats(original[1][2]-original[1][j],diff)
        row.update(different=int((picks[:,2]!=picks[:,j]).sum()),
                   lower=int((diff<0).sum()),higher=int((diff>0).sum()))
        output['contrasts'][key]=row
    lo,hi=output['contrasts']['direct_minus_spearman']['interval']
    output['verdict']='favors direct' if hi<0 else 'contradicts direct' if lo>0 else 'inconclusive'
    return output


def main():
    start=time.monotonic()
    source=EXP37/'results'
    receipt=json.loads((source/'execution.json').read_text())
    prior=json.loads((source/'summary.json').read_text())['selection']
    path=source/'panel.csv'
    assert receipt['complete'] and hashlib.sha256(path.read_bytes()).hexdigest()==receipt['panel_sha256']
    with path.open(newline='') as f:
        rows=list(csv.DictReader(f))
    assert [r['fold'] for r in rows]==['dev']*64+['test']*160+['validation']*40
    assert len(set(r['key'] for r in rows))==264
    def two(prefix,kind):
        return np.array([[kind(r[prefix+str(i)]) for i in (1,2)] for r in rows])
    scores=[two('s',int),two('reward_',float)]
    y=two('rating_',int)
    pref=np.array([int(r['preference']) for r in rows])
    base=decision(scores,y,pref,np.arange(264))
    for j,c in enumerate(CRITERIA):
        m=MODELS[base[0][j]]
        assert prior['picks'][c]==m
        assert prior['models'][m]['test']['loss'][0]==base[1][j]
    res=[]
    for i,ids in enumerate(draws()):
        if time.monotonic()-start>1800:
            raise TimeoutError('Analysis exceeded the 30-minute bound')
        res.append(decision(scores,y,pref,ids))
        if i%100==0:
            print('completed',i+1,'seconds',round(time.monotonic()-start,1),flush=True)
    output=report(base,res)
    output['panel_sha256']=receipt['panel_sha256']
    dest=HERE/'results'
    dest.mkdir(exist_ok=True)
    (dest/'selection.json').write_text(json.dumps(output,sort_keys=True,indent=2,allow_nan=False)+'\n')
    print(output['verdict'])


if __name__=='__main__':
    main()
