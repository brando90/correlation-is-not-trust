"""Match the frozen 20 IDs and the full original panel, without releasing text."""
import csv
import gzip
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import binomtest, fisher_exact

HERE=Path(__file__).resolve().parents[1]
EX=HERE.parent
OUT=HERE/'results'
sys.path.insert(0,str(next(EX.glob('37_*/scripts'))))
from prepare import norm, sources

RAW='53435e0e2926620bf08ce91f278d7368ee6903f416a47764fe8839f3b71b3ab4'
H={}


def get(path):
    H[str(path.relative_to(EX))]=hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text())


def interval(a):
    if not len(a):
        return None
    v=np.array(a)
    rng=np.random.default_rng(20261225)
    q=np.quantile(rng.choice(v,(10000,len(v))).mean(axis=1),[.025,.975])
    return [float(v.mean()),*q.tolist()]


def summarize(rows):
    n=len(rows)
    seen=[r for r in rows if r['orientation'] is not None]
    count=sum(r['orientation']==1 for r in seen)
    ties=sum(r['orientation']==0 for r in seen)
    m=len(seen)
    ci=list(binomtest(count,m).proportion_ci()) if m else None
    return dict(n=n,matched=m,lower=count,ties=ties,higher=m-count-ties,cp95=ci,
                full_bounds=[count/n,(count+n-m)/n],
                raw_preference=interval([r['raw_preference'] for r in seen]),
                cross_correctness=interval([r['cross_correctness'] for r in rows
                                            if r['cross_correctness'] is not None]))


def choice_arm(path):
    H[str(path.relative_to(EX))]=hashlib.sha256(path.read_bytes()).hexdigest()
    val={}
    with path.open(newline='') as f:
        for r in csv.DictReader(f):
            if int(r["valid"])==0:
                continue
            k,o=r["pair_id"],r["order"]
            assert o in ('good_first','bad_first') and r['choice'] in ('A','B')
            assert int(r['picked_good'])==int((o=='good_first')==(r['choice']=='A'))
            assert o not in val.setdefault(k,{})
            val[k][o]=1-int(r['picked_good'])
    return {k:sum(orders.values())/2 for k,orders in val.items() if len(orders)==2}


def run(root):
    data=sources(root)
    raw=root/'disagreements.jsonl.gz'
    assert hashlib.sha256(raw.read_bytes()).hexdigest()==RAW
    selected=get(OUT/'frozen_ids.json')
    exp31=next(EX.glob('31_*/results'))
    ids=get(exp31/'manifest_exp31a.json')['pair_ids']
    project=get(next(EX.glob('37_*/results/manifest.json')))
    groups={k:g for g,v in selected.items() for k in v}
    cat={r['pair_id']:r['category'] for r in get(next(EX.glob('32_*/results/adjudication_exp32c.json')))['pairs']}
    assert set(cat)==set(selected['joint_inv_pairs']) and len(set(ids))==87
    assert len(groups)==20 and set(groups)<=set(ids)
    pref=data['preference']
    reserved={norm(pref[r['row']]['prompt']) for r in project['items']}
    arms={m:choice_arm(exp31/f'choices_{m}_exp31a_pw.csv') for m in ['astra_codex','opus55_claude']}
    cohort={k for k in ids if all(d.get(k)==1 for d in arms.values())}
    assert cohort==set(cat)
    high_low={k:[data['validation'][int(i)] for i in k.split('_')[1:]] for k in ids}
    prompts={p['prompt'] for pair in high_low.values() for p in pair}
    assert len(prompts)==87 and not {norm(x) for x in prompts}&reserved
    annot={}
    with gzip.open(raw) as stream:
        for r in map(json.loads,stream):
            if r['prompt'] not in prompts:
                continue
            key=r['prompt'],r['response']
            assert key not in annot
            annot[key]=r['correctness']
    out=[]
    for k in sorted(ids):
        high,low=high_low[k]
        q=high['prompt']
        assert q==low['prompt'] and high['correctness']-low['correctness']>=3
        h,l=high['response'],low['response']
        assert h!=l
        matches=[r for r in pref if r['split']=='val' and r['prompt']==q
                 and {r['response_1'],r['response_2']}=={h,l}]
        assert len(matches)<=1
        direction=raw_score=vote_n=None
        if matches:
            r=matches[0]
            sign=1 if r['response_2']==l else -1
            direction=int(np.sign(r['preference_strength']))*sign
            votes=[sign*v['strength'] for v in r['all_preferences_unprocessed']]
            vote_n=len(votes)
            raw_score=sum(1 if a>0 else .5 if a==0 else 0 for a in votes)/vote_n
        a,b=annot.get((q,h)),annot.get((q,l))
        cross=sum(i<j for i in a for j in b)/(len(a)*len(b)) if a and b else None
        out.append(dict(id=k,group=groups.get(k,'other'),category=cat.get(k),
                        orientation=direction,raw_preference=raw_score,votes=vote_n,
                        cross_correctness=cross,original_error={m:d.get(k) for m,d in arms.items()}))
    stats={g:summarize([r for r in out if r['group']==g]) for g in selected}
    stats['all']=summarize(out)
    matrix=[[stats[g]['lower'],stats[g]['matched']-stats[g]['lower']]
            for g in ('joint_inv_pairs','control_pairs')]
    comparison=dict(matrix=matrix,p=float(fisher_exact(matrix,alternative='two-sided').pvalue))
    categories={k:summarize([r for r in out if r['category']==k]) for k in sorted(set(cat.values()))}
    change={}
    for m in arms:
        v=[(r['orientation'],r['original_error'][m]) for r in out if r['orientation'] in (1,-1)
           and r['original_error'][m] is not None]
        old=[x for _,x in v]
        new=[1-x if y==1 else x for y,x in v]
        change[m]=dict(n=len(v),original=interval(old),preference=interval(new),
                       preference_minus_original=interval([b-a for a,b in zip(old,new)]))
    result=dict(group=stats,comparison=comparison,categories=categories,decision=change,items=out,
                sources=H)
    (OUT/'check.json').write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('items','sources')}))


if __name__=='__main__':
    run(Path(sys.argv[1]))
