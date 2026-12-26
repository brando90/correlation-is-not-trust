"""Sharp finite-panel bounds for Experiment 37 if the time limit binds."""
import csv
from itertools import product
import json
from pathlib import Path

FOLDER=Path(__file__).resolve().parents[1]/'results'


def extrema(row):
    """Enumerate the feasible completions, retaining known scores and orders."""
    choices=[]
    for key,options in [('s1',range(5)),('s2',range(5)),('ab','AB'),('ba','AB')]:
        value=row[key]
        choices.append(options if value in (None,'') else [value])
    target=2 if int(row['preference'])>0 else 1
    diffs=[]
    for a,b,ab,ba in product(*choices):
        a,b=int(a),int(b)
        vote1=1 if ab=='A' else 2
        vote2=2 if ba=='A' else 1
        errors=((vote1!=target)+(vote2!=target))/2
        score_error=int((1 if a>b else 2)!=target)
        diffs.append(0. if a==b else score_error-errors)
    return min(diffs), max(diffs)


def bounds(path,missing):
    with path.open(newline='') as f:
        items=list(csv.DictReader(f))
    assert len(items)==len({r['key'] for r in items})==264
    absent=set(missing)
    assert absent<={r['key']+'-'+k for r in items for k in ['s1','s2','ab','ba']}
    rows=[]
    for row in items:
        if row['fold']=='dev':
            continue
        for key in ['s1','s2','ab','ba']:
            if row['key']+'-'+key in absent:
                row[key]=''
        rows.append(extrema(row))
    assert len(rows)==200
    return dict(test_n=len(rows),fixed=sum(a==b for a,b in rows),
                best=sum(a for a,b in rows)/200,worst=sum(b for a,b in rows)/200)


if __name__=='__main__':
    receipt=json.loads((FOLDER/'execution.json').read_text())
    missing=receipt.get('original_missing',receipt['qwen_missing'])
    print(json.dumps(bounds(FOLDER/'panel.csv',missing),indent=2))
