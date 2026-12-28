import numpy as np
import pytest

from scripts.web_388_boundary import compare


def square():
    pts = np.array([[0.,0,0],[1,0,0],[1,1,0],[0,1,0]])
    return np.stack((pts, np.roll(pts, -1, axis=0)), axis=1)


def test_reversed_permuted_and_shifted_loop():
    a = square()
    b = a[[2,0,3,1], ::-1] + [0,0,.001]
    result = compare(a,b)
    assert result["matched_edges"] == 4
    assert result["lower_mm"] == pytest.approx(1.)
    assert result["upper_mm"] == pytest.approx(1.)


def test_matching_count_cannot_hide_crossed_edges_or_ties():
    a = square()
    b = a.copy()
    b[[0,2],1] = b[[2,0],1]
    with pytest.raises(ValueError, match="Mapped edges"):
        compare(a,b)
    with pytest.raises(ValueError, match="ambiguous"):
        compare(a,a+[.5,0,0])
