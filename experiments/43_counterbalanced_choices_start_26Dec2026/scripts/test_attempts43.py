import pytest
from release43 import audit


def test_failures():
    jobs = {f'{i}-000':'digest' for i in range(384)}
    start = dict(id='0-000', attempt=1, request='digest')
    error = dict(start, failure='TimeoutError')
    ok = dict(start, attempt=2, value='A')
    valid, receipt = audit([error, ok], jobs)
    assert valid == {'0-000':'A'} and receipt['possible_b'] == [0,383/384]
    assert len(receipt['missing']) == 383
    for bad in ([ok], [error,dict(ok,request='different')], [error,dict(ok, value='C')],
                [dict(start, value='A'), ok], [dict(start,id='1-000',value='B')]):
        with pytest.raises(AssertionError):
            audit(bad, jobs)
