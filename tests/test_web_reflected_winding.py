import numpy as np
import pytest

from scripts.screen_web_reflected_winding import audit, facing


def test_reflection_requires_front_face_change():
    p = np.array([[0., 0., 0.], [1., 0., 0.], [0., 1., 0.]])
    f = np.array([[0, 1, 2], [0, 0, 0]])
    r = facing(p, f, np.diag([-2., 1., 1.]))
    assert r == dict(valid_faces=1, degenerate_faces=1, naive_reversed=1, corrected_reversed=0)
    with pytest.raises(ValueError):
        facing(p, f, np.zeros((3, 3)))


def test_pinned_workcell():
    result = audit()
    assert result["identity"]["naive_reversed"] == 0
    assert result["reflection"]["naive_reversed"] == result["reflection"]["valid_faces"]
    assert result["reflection"]["corrected_reversed"] == 0
