import numpy as np
from analyze49 import measure


def test_strict_parser_and_direction():
    lo, hi = measure(np.array([list(s) for s in ('BAB', 'AAB', '???', 'BA?', 'B?B')]),
                     np.array([True, True, False, False, False]))
    np.testing.assert_equal(lo['label'], [0, 1, 0, 0, 0])
    np.testing.assert_equal(hi['label'], [0, 1, 1, 0, 1])
    np.testing.assert_equal(lo['repeat'], [0, 1, 0, 0, 0])
    np.testing.assert_equal(lo['excess'], [0, 0, -1, -1, 0])
    np.testing.assert_equal(hi['excess'], [0, 0, 1, 0, 1])
    np.testing.assert_equal(lo['parse'], [1, 1, 0, 1, .5])
    np.testing.assert_equal(hi['error'], [0, .5, 1, 1, 1])
