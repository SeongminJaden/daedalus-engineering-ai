import numpy as np

from scripts.check_web400_crossings import crossings


def test_strict_crossing_excludes_contact_and_coplanar_overlap():
    base = [[0, 0, 0], [4, 0, 0], [0, 4, 0]]
    blade = [[1, 1, -1], [1, 1, 1], [5, 1, 1]]
    pair = np.array([base, blade], dtype=float)
    assert list(crossings(pair)) == [(0, 1)]
    assert list(crossings(pair[::-1, ::-1])) == [(0, 1)]
    pair[1, 0, 2] = 0
    assert not list(crossings(pair))
    pair[1, :, 2] = 0
    assert not list(crossings(pair))
