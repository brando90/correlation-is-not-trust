"""Factor contrasts and preference losses. Eight cells share one prompt."""
import csv
import hashlib
import json
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parents[1]/'results'
CELLS = [f'{i:03b}' for i in range(8)]
SEED = 2026122643


def load():
    receipt = json.loads((OUT/'execution.json').read_text())
    path = OUT/'panel.csv'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == receipt['panel']
    if receipt['missing'] or receipt['valid'] != 528:
        raise ValueError('Incomplete run. Report the bounds in execution.json only.')
    with path.open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len({r['key'] for r in rows}) == 48
    assert all(int(r['first']) == 1 + i % 2 for i,r in enumerate(rows))
    return rows


def measures(rows):
    def numbers(k):
        return np.array([int(r[k]) for r in rows])

    def b(k):
        choices = [r[k] for r in rows]
        if set(choices) - {'A', 'B'}:
            raise ValueError('Invalid choice')
        return np.array(choices) == 'B'

    first_is_two = numbers('first') == 2
    truth_two = numbers('preference') > 0
    assert np.all(np.isin(numbers('preference'), [-3,-2,-1,1,2,3]))
    scores = np.column_stack([numbers('s1'), numbers('s2')])
    assert np.all((scores >= 0) & (scores <= 4))
    length = numbers('chars_2') - numbers('chars_1')
    sd = scores[:, 1] - scores[:, 0]
    ties = sd == 0
    labels = np.column_stack([b(k) for k in CELLS])
    # B is second in 0xx and first in 1xx. Return to dataset identity.
    second = labels ^ (np.arange(8) >= 4)
    picked_two = first_is_two[:, None] ^ second
    repeated = b('000') != b('rep')
    out = dict(b=labels.mean(1), b_both_end_a=labels[:, [3,7]].mean(1),
               same_input_change=repeated, tie=ties, ceiling=(scores == 4).mean(1),
               double_ceiling=(scores == 4).all(1))
    for i, k in enumerate(CELLS):
        out['b_' + k] = labels[:, i]
    for axis, name in enumerate(('field', 'instruction', 'enum')):
        mask = 4 >> axis
        ab = np.array([i for i in range(8) if not i & mask])
        ba = ab | mask
        out['b_effect_' + name] = labels[:,ab].mean(1) - labels[:,ba].mean(1)
        changed = picked_two[:,ab] != picked_two[:,ba]
        out['switch_' + name] = changed.mean(1)
        out['excess_' + name] = changed.mean(1) - repeated
        out['any_change_' + name] = changed.any(1)

    def loss(delta):
        return np.where(delta == 0, .5, (delta > 0) != truth_two)

    direct = (picked_two != truth_two[:, None]).mean(1)
    point = loss(sd)
    long = loss(length)
    policies = dict(direct=direct, scores=point, compare_ties=np.where(ties, direct, point),
                    length_ties=np.where(ties, long, point), length=long)
    out.update(policies)
    for k, val in policies.items():
        if k != 'compare_ties':
            out['compare_ties_minus_' + k] = policies['compare_ties'] - val
    return out


def evaluate(rows):
    n = len(rows)
    assert n == 48
    draws = np.random.default_rng(SEED).integers(n, size=(10000,n))
    metrics = measures(rows)
    result = {}
    for name, array in metrics.items():
        v = array.astype(float)
        lo, hi = np.percentile(v[draws].mean(1), [2.5, 97.5])
        result[name] = [float(v.mean()), float(lo), float(hi)]
    # Resample entire prompts also for the conditional ceiling fraction.
    den = metrics['tie'][draws].sum(1)
    num = metrics['double_ceiling'][draws].sum(1)
    t = int(metrics['tie'].sum())
    c = int(metrics['double_ceiling'].sum())
    if t:
        result['ceiling_given_tie'] = [c/t, *np.percentile(num[den>0]/den[den>0], [2.5,97.5]).tolist()]
    _, lo, hi = result['b']
    verdict = 'above half' if lo > .5 else ('below half' if hi < .5 else 'inconclusive')
    return dict(prompts=n, b_count=round(result['b'][0]*384), ties=t, ceiling_ties=c,
                seed=SEED, draws=len(draws), metrics=result, verdict=verdict,
                calls=dict(direct=n, scores=2*n, compare_ties=2*n+t, length_ties=2*n, length=0),
                zero_event_upper_bound_per_prompt=1-.025**(1/n))


if __name__ == '__main__':
    result = evaluate(load())
    (OUT/'layout.json').write_text(json.dumps(result, sort_keys=True, indent=2, allow_nan=False)+'\n')
    print(result['verdict'], result['metrics']['b'])
