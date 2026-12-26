"""One local Ollama call per blinded prompt. Checkpoint numeric outputs only."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import urllib.request

from prepare import DIGEST, MODEL, HERE, digest, make

URL='http://127.0.0.1:11434/api/'
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))


def api(path,body=None):
    request=urllib.request.Request(URL+path,data=None if body is None else json.dumps(body).encode(),
                                   headers={'Content-Type':'application/json'})
    with OPENER.open(request,timeout=120) as result:
        return json.load(result)


def invoke(uid,prompt):
    score=uid.split('-')[-1] in ('s1','s2')
    allowed=list(range(5)) if score else ['A','B']
    schema=dict(type='integer' if score else 'string',enum=allowed)
    res=api('chat',dict(model=MODEL,stream=False,think=False,format=schema,keep_alive='2m',
           messages=[dict(role='user',content=prompt)],
           options=dict(seed=20261225,temperature=0,num_predict=12,num_ctx=8192)))
    assert res['model']==MODEL and res['done'] and res['done_reason']=='stop'
    assert not res['message'].get('thinking') and res['prompt_eval_count']<8192
    value=json.loads(res['message']['content'])
    assert type(value)==type(allowed[0]) and value in allowed
    return dict(value=value,tokens_in=res['prompt_eval_count'],tokens_out=res['eval_count'],
                nanoseconds=res['total_duration'])


def main(root):
    manifest,tasks=make(root)
    assert manifest==json.loads((HERE/'results/manifest.json').read_text())
    assert len(tasks)==1056 and api('version')['version']=='0.40.8'
    assert any(m['digest']==DIGEST and m['name']==MODEL for m in api('tags')['models'])
    path=root/'qwen.jsonl'
    records=[json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
    end=time.monotonic()+3*3600
    assert all(r['request']==digest(tasks[r['id']]) for r in records)
    done={r['id'] for r in records if 'value' in r}
    print('starting',MODEL,DIGEST,'already done',len(done),flush=True)
    errors=0
    with path.open('a') as f:
        for i,(uid,prompt) in enumerate(tasks.items(),1):
            if uid in done:
                continue
            count=sum(r['id']==uid for r in records)
            for attempt in range(count+1,3):
                if time.monotonic()>end:
                    raise TimeoutError('bounded runtime exceeded')
                rec=dict(id=uid,request=digest(prompt),attempt=attempt,utc=int(time.time()))
                try:
                    rec.update(invoke(uid,prompt))
                    done.add(uid)
                    errors=0
                except Exception as exc:
                    errors+=1
                    rec['failure']=type(exc).__name__
                f.write(json.dumps(rec)+'\n')
                f.flush()
                os.fsync(f.fileno())
                if i<=3 or i%25==0 or 'failure' in rec:
                    print(i, 'complete',len(done), 'attempt',attempt,rec.get('failure','ok'),
                          'ms',rec.get('nanoseconds',0)//1000000,flush=True)
                if errors>=4:
                    raise RuntimeError('consecutive failure limit')
                if uid in done:
                    break
    print('terminal',len(done),'of',len(tasks),flush=True)


if __name__=='__main__':
    main(Path(sys.argv[1]))
