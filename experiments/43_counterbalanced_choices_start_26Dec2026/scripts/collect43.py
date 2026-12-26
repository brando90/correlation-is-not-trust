"""Counterbalance three orders within prompts, without changing response positions."""
import itertools
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parents[1]
OLD = next(HERE.parent.glob("37_*"))
sys.path.insert(0, str(OLD / "scripts"))
from prepare import digest, freeze, requests, sources, PAIR, MODEL, DIGEST
from collect import api, invoke


def plan(root):
    data = sources(root)
    _, extended = freeze(data, train_count=272)
    previous = json.loads((OLD / 'results/manifest.json').read_text())['items']
    assert extended[:224] + extended[272:] == previous
    new = extended[224:272]
    base = requests(data, new)
    jobs = {}
    for i, item in enumerate(new):
        key = item['key']
        # Alternate which dataset response is shown first in the hash-sorted list.
        orig = base[key + ('-ab' if i % 2 == 0 else '-ba')]
        data_row = json.loads(orig.split('\n', 1)[1])
        for code in [''.join(c) for c in itertools.product('01', repeat=3)] + ['rep']:
            layout, instruction, enum = ('000' if code == 'rep' else code)
            fields = 'AB' if layout == '0' else 'BA'
            record = {'user': data_row['user'], fields[0]: data_row['A'], fields[1]: data_row['B']}
            prefix = PAIR if instruction == '0' else PAIR.replace('A or B.', 'B or A.')
            text = prefix + '\n' + json.dumps(record, ensure_ascii=False)
            jobs[key + '-' + code] = (text, 'AB' if enum == '0' else 'BA')
        for suffix in ('-s1', '-s2'):
            jobs[key + suffix] = (base[key + suffix], '')
    assert len(jobs) == 528
    order = sorted(jobs, key=lambda uid: digest('20261226-exp43-' + uid))
    frozen = {uid: digest(json.dumps(jobs[uid])) for uid in order}
    return dict(items=new, requests=frozen), jobs


def choice(text, enum):
    result = api('chat', dict(model=MODEL, stream=False, think=False,
                 format=dict(type='string', enum=list(enum)), keep_alive='2m',
                 messages=[dict(role='user', content=text)],
                 options=dict(seed=20261225, temperature=0, num_predict=12, num_ctx=8192)))
    assert result['model'] == MODEL and result['done'] and result['done_reason'] == 'stop'
    assert not result['message'].get('thinking') and result['prompt_eval_count'] < 8192
    value = json.loads(result['message']['content'])
    assert value in list(enum)
    return dict(value=value, tokens_in=result['prompt_eval_count'], tokens_out=result['eval_count'],
                nanoseconds=result['total_duration'])


def run(root, manifest, jobs):
    assert api('version')['version'] == '0.40.8'
    assert any(m['digest'] == DIGEST and m['name'] == MODEL for m in api('tags')['models'])
    end = time.monotonic() + 7200
    errors = valid = 0
    with (root / 'qwen43.jsonl').open('x') as log:
        for i, (uid, sha) in enumerate(manifest['requests'].items(), 1):
            text, enum = jobs[uid]
            for attempt in (1, 2):
                if time.monotonic() >= end:
                    raise TimeoutError('Registered limit reached')
                row = dict(id=uid, request=sha, attempt=attempt, utc=int(time.time()))
                try:
                    row.update(choice(text, enum) if enum else invoke(uid, text))
                    errors = 0
                    valid += 1
                except Exception as exc:
                    errors += 1
                    row['failure'] = type(exc).__name__
                log.write(json.dumps(row) + '\n')
                log.flush()
                os.fsync(log.fileno())
                if i <= 3 or i % 25 == 0 or errors:
                    print(i, valid, attempt, row.get('failure', 'ok'), flush=True)
                if errors >= 4:
                    raise RuntimeError('Four consecutive failures')
                if not errors:
                    break
    print('terminal', valid, len(jobs), flush=True)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    manifest, jobs = plan(root)
    path = HERE / 'results/manifest.json'
    payload = json.dumps(manifest, indent=2) + '\n'
    if sys.argv[2] == 'freeze':
        with path.open('x') as f:
            f.write(payload)
        print(digest(payload))
    elif sys.argv[2] == 'run':
        assert payload == path.read_text()
        run(root, manifest, jobs)
    else:
        raise ValueError('Expected freeze or run')
