"""Validate attempts once the run exits. Store numbers and identifiers only."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
import sys

from collect43 import HERE, plan, sources

OUT = HERE / 'results'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(records, requests):
    calls = Counter()
    valid = {}
    errors = []
    for row in records:
        uid = row['id']
        calls[uid] += 1
        assert uid not in valid and requests[uid] == row['request']
        assert calls[uid] == row['attempt'] <= 2
        if 'failure' in row:
            assert 'value' not in row
            errors.append([uid, row['attempt'], row['failure']])
            continue
        value = row['value']
        if uid.endswith(('-s1', '-s2')):
            assert type(value) is int and value in range(5)
        else:
            assert value in ('A', 'B')
        valid[uid] = value
    assert list(calls) == list(requests)[:len(calls)]
    assert [r['id'] for r in records] == list(calls.elements())
    assert all(k in valid or calls[k] == 2 for k in list(calls)[:-1])
    primary = [k for k in requests if k.split('-')[-1][0] in '01']
    assert len(primary) == 384
    missing = [k for k in requests if k not in valid]
    win = sum(valid.get(k) == 'B' for k in primary)
    unknown = sum(k not in valid for k in primary)
    return valid, dict(planned=len(requests), attempts=len(records), valid=len(valid),
                       failures=errors, missing=missing, possible_b=[win/384, (win+unknown)/384],
                       tokens_in=sum(r.get('tokens_in', 0) for r in records),
                       tokens_out=sum(r.get('tokens_out', 0) for r in records))


def release(root):
    exit_code = int((root/'run43.exit').read_text())
    assert sha(OUT/'manifest.json') == '2ebce0ac0df3a4af02d2b752794f962c765b911a05cd74773882d59f0e76404f'
    manifest, _ = plan(root)
    assert manifest == json.loads((OUT/'manifest.json').read_text())
    data = sources(root)['preference']
    path = root/'qwen43.jsonl'
    valid, receipt = audit(list(map(json.loads, path.read_text().splitlines())), manifest['requests'])
    receipt.update(journal=sha(path), exit_code=exit_code)
    panel = []
    for i, item in enumerate(manifest['items']):
        key = item['key']
        raw = data[item['row']]
        obs = dict(key=key, first=1 + i % 2, preference=raw['preference_strength'],
                   chars_1=len(raw['response_1']), chars_2=len(raw['response_2']))
        for code in ['s1','s2'] + [f'{k:03b}' for k in range(8)] + ['rep']:
            obs[code] = valid.get(key + '-' + code)
        panel.append(obs)
    with (OUT/'panel.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(panel[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(panel)
    receipt.update(panel=sha(OUT/'panel.csv'))
    (OUT/'execution.json').write_text(json.dumps(receipt, indent=2, sort_keys=True) + '\n')
    print({k: receipt[k] for k in ['attempts','valid','possible_b','exit_code']})


if __name__ == '__main__':
    release(Path(sys.argv[1]))
