import numpy as np
import pytest

from scripts.screen_web_accessor_bounds import audit, check, overlap


def test_bounds_and_invalid_inputs():
    p = np.array([[0., 0., 0.], [1., 1., 1.]])
    assert check(p, [0, 0, 0], [1, 1, 1])["outside_vertices"] == 0
    assert check(p, [2, 0, 0], [3, 1, 1])["outside_vertices"] == 2
    assert not overlap([2, 0, 0], [3, 1, 1], [0, 0, 0], [1, 1, 1])
    with pytest.raises(ValueError):
        check(p, [1, 0, 0], [0, 1, 1])


def test_stale_metadata_control():
    r = audit()
    assert r["source"]["outside_vertices"] == 0
    assert r["stale"]["outside_vertices"] > 0
    assert r["source_overlaps_local_view"] and not r["stale_overlaps_local_view"]
