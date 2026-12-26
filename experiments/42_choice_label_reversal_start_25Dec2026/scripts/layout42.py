"""Estimate paired choice, label and position contrasts on the frozen numeric panel."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

EXP=Path(__file__).resolve().parents[1]
PANEL=next(EXP.parent.glob('37_*/results/panel.csv'))
OUT=EXP/'results'
SEED=2026122542


def evaluate(rows,swaps):
    ab=np.array([[r['ab'],r['ba']] for r in rows])
    ba=np.array([[swaps[r['key']+s] for s in ['-ab','-ba']] for r in rows])
    assert set(ab.ravel())<=set('AB') and set(ba.ravel())<=set('AB')
    n=len(rows)
    held=np.array([r['fold'] for r in rows])
    rng=np.random.default_rng(SEED)
    parts=[np.flatnonzero(held==x) for x in ['test','validation']]
    assert [len(v) for v in parts]==[160,40] and n==200
    ix=np.column_stack([rng.choice(v,size=(10000,len(v))) for v in parts])

    def ci(a):
        a=np.asarray(a,dtype=float)
        assert a.shape==(200,) and np.isfinite(a).all()
        return [float(a.mean()),*np.percentile(a[ix].mean(axis=1),[2.5,97.5]).tolist()]

    def diff(col1,col2):
        return np.array([int(r[col2])-int(r[col1]) for r in rows])

    truth=np.sign(np.array([int(r['preference']) for r in rows]))
    assert np.all(abs(truth)==1)
    score=np.sign(diff('s1','s2'))
    length=np.sign(diff('chars_1','chars_2'))
    point=(1-score*truth)/2
    longer=(1-length*truth)/2
    ties=score==0
    # Each column names the label on response 2, once per physical order.
    old=np.where(ab==np.array(['B','A']),1,-1)
    new=np.where(ba==np.array(['A','B']),1,-1)
    assert np.array_equal(old==new,ab!=ba)
    p0=(ab=='B').mean(axis=1)
    p1=(ba=='B').mean(axis=1)
    same=(ab==ba).mean(axis=1)
    report=dict(seed=SEED,n=n,ties=int(ties.sum()),old_b=ci(p0),new_b=ci(p1),
        delta_b=ci(p1-p0),same_label=ci(same),same_position=ci(1-same),
        transition={a+b:int(((ab==a)&(ba==b)).sum()) for a in 'AB' for b in 'AB'},
        verdict='B persists' if ci(p1)[1]>.5 else 'second preferred' if ci(p1)[2]<.5 else 'inconclusive',
        point=ci(point),longer=ci(longer),length_on_ties=ci(np.where(ties,longer,point)),
        length_on_ties_minus_point=ci(np.where(ties,longer-point,0)))
    for tag,matrix in [('original',old),('swapped',new),('balanced',np.column_stack((old,new)))]:
        pair=(matrix!=truth[:,None]).mean(axis=1)
        routed=np.where(ties,pair,point)
        res=dict(pair=ci(pair),routed=ci(routed),routed_minus_pair=ci(routed-pair),
                 routed_minus_point=ci(routed-point),
                 routed_minus_length_on_ties=ci(routed-np.where(ties,longer,point)))
        if matrix.shape[1]==2:
            res['flips']=ci(matrix[:,0]!=matrix[:,1])
        report[tag]=res
    return report


def load():
    assert hashlib.sha256(PANEL.read_bytes()).hexdigest()=='2641e14e411fd9ebd109a171eb528392c62ede9f7ae76dcb7ff3637682fec6f3'
    with PANEL.open() as f:
        rows=[r for r in csv.DictReader(f) if r['fold']!='dev']
    file=OUT/'relabel.csv'
    receipt=json.loads((OUT/'execution.json').read_text())
    assert receipt['valid']==400 and receipt['csv']==hashlib.sha256(file.read_bytes()).hexdigest()
    with file.open() as f:
        q=list(csv.DictReader(f))
    swaps={v['id']:v['label'] for v in q}
    assert len(q)==len(swaps)==400
    assert swaps.keys()=={r['key']+s for r in rows for s in ['-ab','-ba']}
    return rows,swaps


if __name__=='__main__':
    z=evaluate(*load())
    (OUT/'layout.json').write_text(json.dumps(z,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print(z['verdict'],z['new_b'],z['transition'])
