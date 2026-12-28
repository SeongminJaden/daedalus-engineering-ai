import numpy as np
import pytest

from scripts import tag_turn_payload as audit


def test_registered_probe_patterns():
    cases = audit.report()["cases"]
    assert cases["identity"]["wrong_cells"] == cases["pivot"]["wrong_cells"] == [0]*9
    assert cases["step"]["wrong_cells"] == [0, 0, 0, 10, 0, 10, 0, 10, 0]
    assert cases["mirror"]["wrong_cells"] == [16]*9


def test_probe_axis_and_bounds():
    origin = np.zeros((1, 2))
    basis = np.eye(2)[None] * 160
    image = np.indices((160, 160))[1] >= 80
    ref = origin, basis
    mirrored = np.array([[160, 0]]), basis * [-1, 1]
    assert audit.sample(ref, mirrored, image) == [36]
    with pytest.raises(ValueError, match="outside"):
        audit.sample(ref, (origin+160, basis), image)
