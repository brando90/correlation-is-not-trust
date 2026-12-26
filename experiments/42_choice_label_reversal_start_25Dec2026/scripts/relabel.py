"""Display identical responses in identical positions with the field names swapped."""
from pathlib import Path
import json
import os
import sys
import time

EXP=Path(__file__).resolve().parents[1]
ORIGINAL=next(EXP.parent.glob('37_*'))
sys.path.insert(0,str(ORIGINAL/'scripts'))
from prepare import make, digest, PAIR, MODEL, DIGEST
from collect import invoke, api


def relabel(prompt):
    prefix=PAIR+'\n'
    assert prompt.startswith(prefix)
    data=json.loads(prompt[len(prefix):])
    assert list(data)==['user','A','B']
    obj=dict(user=data['user'],B=data['A'],A=data['B'])
    return prefix+json.dumps(obj,ensure_ascii=False)


def inputs(root):
    manifest,tasks=make(root)
    assert manifest==json.loads((ORIGINAL/'results/manifest.json').read_text())
    held={r['key'] for r in manifest['items'] if r['fold']!='dev'}
    jobs={uid:relabel(p) for uid,p in tasks.items()
          if uid.split('-')[0] in held and uid.endswith(('-ab','-ba'))}
    assert len(jobs)==400
    return jobs


def run(root,jobs):
    assert api('version')['version']=='0.40.8'
    assert any(m['digest']==DIGEST and m['name']==MODEL for m in api('tags')['models'])
    path=root/'qwen42.jsonl'
    errors=0
    valid=0
    end=time.monotonic()+2*3600
    with path.open('x') as f:
        for i,(uid,prompt) in enumerate(jobs.items(),1):
            for attempt in (1,2):
                if time.monotonic()>=end:
                    raise TimeoutError('registered 2-hour limit')
                rec=dict(id=uid,request=digest(prompt),attempt=attempt,utc=int(time.time()))
                try:
                    rec.update(invoke(uid,prompt))
                    errors=0
                    valid+=1
                except Exception as exc:
                    errors+=1
                    rec['failure']=type(exc).__name__
                f.write(json.dumps(rec)+'\n')
                f.flush()
                os.fsync(f.fileno())
                if i<=3 or i%25==0 or errors:
                    print(i,valid,attempt,rec.get('failure','ok'),flush=True)
                if errors>=4:
                    raise RuntimeError('consecutive failure limit')
                if not errors:
                    break
    print('terminal',valid,len(jobs),flush=True)


if __name__=='__main__':
    root=Path(sys.argv[1])
    jobs=inputs(root)
    frozen=json.dumps({k:digest(v) for k,v in jobs.items()},indent=2)+'\n'
    dest=EXP/'results/requests.json'
    if sys.argv[2]=='freeze':
        with dest.open('x') as f:
            f.write(frozen)
        print(len(jobs),digest(frozen))
    elif sys.argv[2]=='run':
        assert frozen==dest.read_text()
        run(root,jobs)
    else:
        raise ValueError('Choose freeze or run')
