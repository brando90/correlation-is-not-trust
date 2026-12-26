"""Replay exactly-agree-or-abstain under repeat and reversed batch order."""
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import binomtest

ROOT=Path(__file__).resolve().parents[1]
SEED=2026122541
SPECS={'DICES':('13','dices','kind','score_0_2',('CRIT_R1','CRIT_R2','CRIT_ORD')),
       'HelpSteer2':('27','exp27','probe_kind','score_0_4',('ORIG_1','ORIG_2','ORD_SWAP'))}


def load(domain):
    number,tag,kind,score,conds=SPECS[domain]
    digests={}
    data=[]
    for arm in ['astra_codex','opus55_claude']:
        path,=ROOT.parent.glob(f'{number}_*/results/scores_{arm}_{tag}.csv')
        digests[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
        batches=defaultdict(dict)
        with path.open(newline='') as f:
            for row in csv.DictReader(f):
                if row[kind] not in conds:
                    continue
                batch=batches[conds.index(row[kind]),row['batch_id']]
                slot=int(row['slot'])
                assert slot not in batch and 1<=slot<=5
                x=int(row[score])
                assert 0<=x<=int(score[-1])
                batch[slot]=(row['item_id'],x)
        result=[{} for _ in conds]
        for (c,b),batch in batches.items():
            ids,x=zip(*(batch[i] for i in range(1,6)))
            if c==2:  # Align every reversed position with its initial slot.
                ids,x=ids[::-1],x[::-1]
            assert ids not in result[c] and len(set(ids))==5
            result[c][ids]=x
        data.append(result)
    assert all(set(a)==set(b) for a,b in zip(*data))
    base,repeat,order=map(set,data[0])
    assert repeat==order and order<=base and len(order)==20
    assert len({k for t in order for k in t})==100
    keys=sorted(order)
    # axes are presentation, original batch, item, judge
    array=np.array([[[[r[c][k][slot] for r in data] for slot in range(5)]
                       for k in keys] for c in range(3)])
    assert array.shape==(3,20,5,2)
    return array,digests,len(base)


def decisions(x):
    a,b=x[...,0],x[...,1]
    return {'astra':a,'opus':b,'mean':(a+b)/2,'agree':np.where(a==b,a,-1)}


def analyze(x):
    n=x.shape[1]*x.shape[2]
    assert x.shape[0]==3 and x.shape[-1]==2
    samples=np.random.default_rng(SEED).integers(x.shape[1],size=(10000,x.shape[1]))

    def ratio(x,sel):
        num=(sel*x).sum(axis=1)
        den=sel.sum(axis=1)
        divisor=den[samples].sum(axis=1)
        valid=divisor>0
        v=num[samples].sum(axis=1)[valid]/divisor[valid]
        return dict(total=int(num.sum()),n=int(den.sum()),
                    point=float(num.sum()/den.sum()) if den.sum() else None,
                    ci=np.quantile(v,[.025,.975]).tolist() if len(v) else None,
                    valid_draws=len(v))

    z=decisions(x)
    first,repeat,rev=z['agree']
    all_items=np.ones_like(first,dtype=bool)
    initial=first!=-1
    out=dict(n=n,batches=len(first),initial=ratio(initial,all_items),policies={})
    for k,(a,b,c) in z.items():
        out['policies'][k]=dict(reversal=ratio(c!=a,all_items),repeat=ratio(b!=a,all_items),
                   excess=ratio((c!=a).astype(int)-(b!=a),all_items))
    for tag,y in [('reversal',rev),('repeat',repeat)]:
        answer=y!=-1
        both=initial&answer
        same=ratio(y!=first,both)
        if same['n'] and same['total']==0:
            same['item_independent_upper']=binomtest(0,same['n']).proportion_ci().high
        out[tag]=dict(answer=ratio(answer,all_items),joint=ratio(both,all_items),
                      lost=ratio(initial&~answer,all_items),gained=ratio(answer&~initial,all_items),
                      accept_change=ratio(answer!=initial,all_items),
                      initial_change=ratio(first!=y,initial),joint_change=same)
        assert (answer!=initial).sum()+same['total']==(first!=y).sum()
    switches=np.argwhere(initial!=(rev!=-1))
    if len(switches):
        i,j=switches[0]
        out['example']=dict(original_slot=int(j+1),reversed_slot=int(first.shape[1]-j),
                           astra_opus=x[:,i,j,:].tolist())
    return out


if __name__=='__main__':
    (ROOT/'results').mkdir(exist_ok=True)
    out={}
    for name in SPECS:
        x,hashes,n=load(name)
        out[name]=dict(analyze(x),input_sha256=hashes,original_batches=n,seed=SEED)
    (ROOT/'results/stability.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    for k,y in out.items():
        print(k,y['policies']['agree'],y['example'] if 'example' in y else '')
        print('initial, final, joint, lost, gained, changed among initial',
              y['initial']['total'],*[y['reversal'][a]['total'] for a in
              ('answer','joint','lost','gained','initial_change')])
