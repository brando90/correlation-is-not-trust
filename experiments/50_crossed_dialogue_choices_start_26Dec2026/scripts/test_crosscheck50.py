"""Tests on the numerical export from the completed study."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import crosscheck50
sys.path.pop(0)


def test_crosscheck():
    crosscheck50.compare()


def test_reconstruct_batches():
    result = crosscheck50.batches()
    for mode, expected in [("repeat",800), ("label",3200)]:
        for split in ("same_shape","different_shape"):
            stat = result[mode][split]
            assert 0 <= stat["restricted_changes"] <= stat["total"]
            assert 0 <= stat["generated_changes"] <= stat["jointly_readable"] <= stat["total"]
        assert sum(s["total"] for s in result[mode].values()) == expected
