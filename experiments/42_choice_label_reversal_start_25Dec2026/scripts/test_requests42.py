"""Check the exact blinded intervention before any new outcomes are read."""
import json
import os
from pathlib import Path
import pytest

from relabel import ORIGINAL, EXP, inputs, make, digest, PAIR


@pytest.mark.skipif(not os.environ.get('HS2_DIR'),reason='requires raw public source')
def test_field_swap_only():
    root=Path(os.environ['HS2_DIR'])
    manifest,before=make(root)
    assert manifest==json.loads((ORIGINAL/'results/manifest.json').read_text())
    held={v['key'] for v in manifest['items'] if v['fold'] in ('validation','test')}
    q=inputs(root)
    assert len(held)==200 and len(q)==400
    assert list(q)==[key for key in before if key[:-3] in held and key[-3:] in ['-ab','-ba']]
    request_file=(EXP/'results/requests.json').read_text()
    assert digest(request_file)=='5575ad7465c6e83aca977eb8028ea030f2bc2a8aa7fa38a40b102ebccb1b6b95'
    assert {k:digest(v) for k,v in q.items()}==json.loads(request_file)
    for uid,v in q.items():
        x,one=before[uid].split('\n',1)
        y,two=v.split('\n',1)
        assert x==y==PAIR
        old,new=map(json.loads,[one,two])
        assert list(old)==['user','A','B'] and list(new)==['user','B','A']
        assert list(old.values())==list(new.values())
        other=q[uid[:-3]+('-ba' if uid.endswith('-ab') else '-ab')]
        alt=json.loads(other.split('\n',1)[1])
        assert new['A']==alt['B'] and new['B']==alt['A']
