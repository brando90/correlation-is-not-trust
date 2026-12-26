"""Compare the prefilled verdicts with the matching 47 cells."""
import csv
import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]
CELLS = ('000', '010', 'rep')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def records(root, number, keys):
    folder = root / 'results'
    meta = json.loads((folder / 'phi.meta.json').read_text())
    path = folder / 'phi.jsonl'
    assert sha(path) == meta['sha'] and meta['rows'] == meta['attempts'] == (600 if number == 49 else 1800)
    assert meta['collector'] == sha(root / f'scripts/collect{number}.py')
    saved = {}
    for row in map(json.loads, path.read_text().splitlines()):
        loc = row['key'], row['cell']
        assert loc not in saved and row['decision'] in ['A', 'B', '?']
        assert 1 <= row['generated'] <= 16
        saved[loc] = row
    cells = CELLS if number == 49 else tuple(f"{i:03b}" for i in range(8)) + ('rep',)
    assert set(saved) == {(key, c) for key in keys for c in cells}
    for key in keys:
        assert saved[key, 'rep']['sha'] == saved[key, '000']['sha'] != saved[key, '010']['sha']
    return meta, saved


def measure(letters, truth):
    # 000 and repeat put response 2 under B. In 010 it is A.
    unknown = letters == '?'
    winners = letters == np.array(['B', 'A', 'B'])
    lo, hi = {}, {}
    for name, x, miss in [('label', winners[:, 0] != winners[:, 1], unknown[:, 0] | unknown[:, 1]),
                          ('repeat', winners[:, 0] != winners[:, 2], unknown[:, 0] | unknown[:, 2]),
                          ('error', winners[:, :2] != truth[:, None], unknown[:, :2])]:
        lo[name] = (x & ~miss).reshape(len(letters), -1).mean(1)
        hi[name] = (x | miss).reshape(len(letters), -1).mean(1)
    lo['excess'], hi['excess'] = lo['label'] - hi['repeat'], hi['label'] - lo['repeat']
    lo['parse'] = hi['parse'] = (~unknown[:, :2]).mean(1)
    return lo, hi


def analyze():
    old, = HERE.parent.glob('47_*')
    common, = HERE.parent.glob('44_*')
    labels = common / 'results/labels.csv'
    assert sha(labels) == '6f347c05d470af58e08d198bd9233c662e764d3f5017775be5eaf72bf6af2f1b'
    with labels.open() as f:
        rows = [r for r in csv.DictReader(f) if r['fold'] == 'test']
    keys = [r['key'] for r in rows]
    truth = np.array([int(r['preference_strength']) > 0 for r in rows])
    a, x = records(old, 47, keys)
    b, y = records(HERE, 49, keys)
    assert len(set(keys)) == 200 and b['prefix']
    assert all(a[k] == b[k] for k in ('model', 'blind', 'requests', 'transformers', 'dtype', 'template', 'eos', 'pad'))
    for loc, new in y.items():
        assert new['old_sha'] == x[loc]['sha'] != new['sha']
        assert new['old_n'] == x[loc]['n'] == new['n'] - len(b['prefix'])
    draws = np.random.default_rng(2026122650).integers(200, size=(20000, 200))

    def report(l, h):
        return {'bounds': [l.mean(), h.mean()],
                'ci95': [np.percentile(l[draws].mean(1), 2.5), np.percentile(h[draws].mean(1), 97.5)]}

    rates, out = [], {}
    for name, log in (('original', x), ('prefix', y)):
        v = np.array([[log[k, c]['decision'] for c in CELLS] for k in keys])
        lo, hi = measure(v, truth)
        stats = {k: report(lo[k], hi[k]) for k in lo}
        for k, col in [('label', 1), ('repeat', 2)]:
            known = lo[k] == hi[k]
            stats[k].update(known=int(known.sum()), switches=int(lo[k].sum()))
        stats['parse']['valid'] = int((v[:, :2] != '?').sum())
        out[name] = stats
        rates.append(lo['parse'])
    diff = rates[1] - rates[0]
    out['gain'] = report(diff, diff)
    l, h = out['gain']['ci95']
    out['verdict'] = 'supported' if l > .2 else 'contradicted' if h < .2 else 'unresolved'
    return out


if __name__ == '__main__':
    result = analyze()
    (HERE / 'results/summary49.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(result['verdict'], result['gain'])
