"""Check actual message and batch construction, independently of model predictions."""
import json
from pathlib import Path
import sys

path = Path(__file__).resolve()
sys.path.insert(0, str(path.parent))
sys.path.insert(0, str(next(path.parents[2].glob('44_*/scripts'))))
from collect44 import partition, requests
from collect47 import parse


def test_single_field_perturbations():
    row = dict(user="question", r1="first", r2="second")
    panel = dict(requests(row, True))
    assert len(panel) == 11 and panel['rep'] == panel['000']
    assert dict(requests(row, False)) == {s: panel[s] for s in ('s1', 's2')}
    for i in range(8):
        code = f"{i:03b}"
        instruction, encoded = panel[code].split('\n')
        fields = json.loads(encoded)
        assert fields.pop("user") == "question"
        assert list(fields) == list("BA" if i & 2 else "AB")
        assert list(fields.values()) == (["second", "first"] if i & 4 else ["first", "second"])
        assert instruction.endswith('B or A.' if i & 1 else 'A or B.')


def test_literal_repeat_is_separate():
    rows = [(dict(key=k), [1, 2, 3]) for k in "abaca"]
    batches = list(partition(rows, 6))
    assert sum(map(len, batches)) == 5
    for batch in batches:
        assert len(batch) == len({r['key'] for r, ids in batch}) <= 2


def test_refuse_to_guess():
    assert [parse(s) for s in [' A\n', 'B', 'A.', 'A or B', 'a', '', 'Response B']] == [
        'A', 'B', '?', '?', '?', '?', '?']
