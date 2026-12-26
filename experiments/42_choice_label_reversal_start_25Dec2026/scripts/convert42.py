"""Validate raw attempts and reconstruct the blinded release after a terminal run."""
import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]


def convert(root):
    assert (root/'qwen42.exit').is_file()
    path=HERE/'results/requests.json'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='5575ad7465c6e83aca977eb8028ea030f2bc2a8aa7fa38a40b102ebccb1b6b95'
    jobs=json.loads(path.read_text())
    file=root/'qwen42.jsonl'
    q={}
    trials=Counter()
    errors=[]
    for r in map(json.loads,file.read_text().splitlines()):
        uid=r['id']
        assert uid not in q and jobs[uid]==r['request']
        trials[uid]+=1
        assert r['attempt']==trials[uid]<=2
        if 'failure' in r:
            assert 'value' not in r
            errors.append(r)
        else:
            assert r['value'] in ['A','B'] and 0<r['tokens_in']<8192 and 0<r['tokens_out']<=12
            q[uid]=r
    assert list(trials)==list(jobs)[:len(trials)]
    out=HERE/'results/relabel.csv'
    with out.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['id','label'])
        for uid in jobs:
            w.writerow([uid,q.get(uid,{}).get('value')])
    n=len(q)
    b=sum(r['value']=='B' for r in q.values())
    receipt=dict(attempts=sum(trials.values()),failures=errors,valid=n,planned=400,
        missing=sorted(jobs.keys()-q.keys()),possible_b=[b/400,(b+400-n)/400],
        tokens_in=sum(r['tokens_in'] for r in q.values()),tokens_out=sum(r['tokens_out'] for r in q.values()),
        journal=hashlib.sha256(file.read_bytes()).hexdigest(),csv=hashlib.sha256(out.read_bytes()).hexdigest())
    (HERE/'results/execution.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
    print(n,receipt['possible_b'])
    if n!=400:
        raise SystemExit('Incomplete. No directional verdict.')


if __name__=='__main__':
    convert(Path(sys.argv[1]))
