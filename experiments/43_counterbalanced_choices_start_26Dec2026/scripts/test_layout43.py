import json
import numpy as np
import pytest
from layout43 import CELLS, OUT, evaluate, load, measures


def fixture():
    return [dict(key=str(i), first=1+i%2, preference=1, s1=4, s2=4,
                 chars_1=1, chars_2=2, rep='B', **dict.fromkeys(CELLS,'B'))
            for i in range(48)]


def test_always_b_and_never_b():
    rows = fixture()
    stats = evaluate(rows)
    m = stats['metrics']
    assert stats['verdict'] == 'above half' and stats['b_count'] == 384
    assert m['direct'] == m['scores'] == m['compare_ties'] == [.5]*3
    assert m['length_ties'] == m['length'] == [0]*3
    assert m['ceiling_given_tie'] == m['switch_field'] == [1]*3
    assert m['switch_enum'] == m['switch_instruction'] == m['same_input_change'] == [0]*3
    assert stats['calls']['compare_ties'] == 144
    assert evaluate([dict(r, **dict.fromkeys(CELLS,'A')) for r in rows])['verdict'] == 'below half'


def test_decoders():
    rows = fixture()
    for bit, name in enumerate(('field','instruction','enum')):
        for row in rows:
            for code in CELLS:
                row[code] = 'B' if code[bit] == '0' else 'A'
        stats = evaluate(rows)
        assert stats['verdict'] == 'inconclusive'
        m = stats['metrics']
        for k in ('field','instruction','enum'):
            assert m['b_effect_'+k] == [float(k==name)]*3
            assert m['switch_'+k] == [float((k==name) != (k=='field'))]*3
        assert m['b_both_end_a'] == ([.5]*3 if bit == 0 else [0]*3)


def test_identity_and_strict_errors():
    rows = fixture()
    for i, row in enumerate(rows):
        row['s2'] = 2
        row['preference'] = 3 if i < 36 else -2
        for k in CELLS:
            # Always select the preferred dataset answer.
            labels = 'BA' if k[0] == '1' else 'AB'
            idx = 0 if row['first'] == (2 if row['preference'] > 0 else 1) else 1
            row[k] = labels[idx]
        row['rep'] = 'A' if row['000'] == 'B' else 'B'
    stats = evaluate(rows)
    m = stats['metrics']
    assert m['scores'][0] == .75 == m['compare_ties_minus_direct'][0]
    assert m['excess_field'] == [-1]*3 and m['direct'] == [0]*3
    assert 'ceiling_given_tie' not in m and stats['calls']['compare_ties'] == 96
    rows[1]['rep'] = 'C'
    with pytest.raises(ValueError):
        measures(rows)


@pytest.mark.skipif(not (OUT/'layout.json').exists(), reason='awaiting all predictions')
def test_published_intervals():
    # Independently invert each layout with a label-to-response dictionary.
    rows = load()
    saved = json.loads((OUT/'layout.json').read_text())
    losses, bcounts, scores = [], [], []
    for row in rows:
        order = [int(row['first']), 3-int(row['first'])]
        target = 1 if int(row['preference']) < 0 else 2
        selected = [dict(zip('AB' if k[0]=='0' else 'BA', order))[row[k]] for k in CELLS]
        losses.append(selected.count(3-target)/8)
        bcounts.append(sum(row[k]=='B' for k in CELLS)/8)
        s1,s2 = int(row['s1']), int(row['s2'])
        scores.append(losses[-1] if s1 == s2 else float((1 if s1>s2 else 2)!=target))
    rng = np.random.default_rng(2026122643)
    samples = rng.choice(48, size=(10000,48), replace=True)
    for name, obs in [('direct', losses), ('b', bcounts), ('compare_ties', scores)]:
        v = np.array(obs)
        values = np.sort(v[samples].mean(1))
        interval = [.025*values[249] + .975*values[250], .975*values[9749] + .025*values[9750]]
        assert saved['metrics'][name] == pytest.approx([v.mean()] + interval)
    assert evaluate(rows) == saved
