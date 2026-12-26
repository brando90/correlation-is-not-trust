"""Validate the full blind journals and export only numerical evaluation data."""
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

from prepare import HERE,make,sources
from reward import WEIGHT_SHA

OUT=HERE/'results'


def read(path):
    with path.open() as f:
        return list(map(json.loads,f))


def assemble(root, terminal=False):
    frozen=json.loads((OUT/'manifest.json').read_text())
    rebuilt,tasks=make(root)
    assert frozen==rebuilt
    raw=read(root/'qwen.jsonl')
    cpu=read(root/'reward.jsonl')
    q,rm={},{}
    attempts=defaultdict(int)
    for record in raw:
        key=record['id']
        assert key in tasks and record['request']==frozen['requests'][key]
        attempts[key]+=1
        assert key not in q and attempts[key]==record['attempt']<=2
        if 'failure' in record:
            assert 'value' not in record
            continue
        value=record['value']
        if key.endswith(('-s1','-s2')):
            assert type(value)==int and 0<=value<=4
        else:
            assert value in ('A','B')
        assert 0<record['tokens_in']<8192 and 0<record['tokens_out']<=12
        q[key]=record
    for record in cpu:
        key=record['id']
        assert key in tasks and key.endswith(('-s1','-s2')) and key not in rm
        assert math.isfinite(record['value']) and record['n_tokens']>0
        rm[key]=record
    complete=len(q)==1056 and len(rm)==528
    if not complete and not terminal:
        raise ValueError(f'Not complete: {len(q)} and {len(rm)}')
    if terminal:
        assert (root/'qwen.exit').exists() and (root/'reward2.exit').exists()
    receipt=json.loads((root/'receipt.json').read_text())
    assert receipt['weights']==WEIGHT_SHA
    data=sources(root)
    annotations={(r['prompt'],r['response']):r['helpfulness'] for s in ['train','validation'] for r in data[s]}
    rows=[]
    for item in frozen['items']:
        row=dict(key=item['key'],fold=item['fold'])
        p=data['preference'][item['row']]
        row['preference']=p['preference_strength']
        votes=[v['strength'] for v in p['all_preferences_unprocessed']]
        assert votes and all(-3<=v<=3 for v in votes)
        row['votes_1']=sum(v<0 for v in votes)
        row['votes_2']=sum(v>0 for v in votes)
        row['votes_tie']=sum(v==0 for v in votes)
        for i in (1,2):
            reply=p[f'response_{i}']
            uid=item['key']+f'-s{i}'
            row[f'rating_{i}']=annotations[p['prompt'],reply]
            row[f'chars_{i}']=len(reply)
            row[f'reward_{i}']=rm.get(uid,{}).get('value')
            row[f'encoded_length_{i}']=rm.get(uid,{}).get('n_tokens')
        for suffix in ('s1','s2','ab','ba'):
            key=item['key']+'-'+suffix
            row[suffix]=q.get(key,{}).get('value')
        rows.append(row)
    assert len(rows)==264
    with (OUT/'panel.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    receipt.update(complete=complete,qwen_planned=1056,qwen_valid=len(q),
                   qwen_attempted=len(raw),cpu_planned=528,cpu_valid=len(cpu),
                   qwen_missing=sorted(tasks.keys()-q.keys()),
                   cpu_missing=sorted(k for k in tasks if k.endswith(('-s1','-s2')) and k not in rm),
                   cpu_truncated=sum(rec['n_tokens']>512 for rec in cpu),
                   input_tokens=sum(v['tokens_in'] for v in q.values()),
                   output_tokens=sum(v['tokens_out'] for v in q.values()),
                   failed_attempts=[rec for rec in raw if 'failure' in rec],
                   panel_sha256=hashlib.sha256((OUT/'panel.csv').read_bytes()).hexdigest(),
                   journals={f:hashlib.sha256((root/f).read_bytes()).hexdigest()
                             for f in ('reward.jsonl','qwen.jsonl')})
    (OUT/'execution.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    print('valid',len(q),len(rm),'truncated',receipt['cpu_truncated'])


if __name__=='__main__':
    assemble(Path(sys.argv[1]),'--terminal' in sys.argv)
