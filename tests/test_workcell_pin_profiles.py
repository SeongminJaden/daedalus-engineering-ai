import numpy as np
import pytest

from scripts.measure_workcell_pin_profiles import enclosed_radius_mm


def test_enclosing_contour_uses_distance_to_edge_in_either_orientation():
    loop = np.array([[-.006, -.006], [.006, -.006], [.006, .006], [-.006, .006], [-.006, -.006]])
    for direction in (loop, loop[::-1]):
        assert enclosed_radius_mm(direction, [.001, 0]) == pytest.approx(5)
        assert enclosed_radius_mm(direction, [.006, 0]) is None
        assert enclosed_radius_mm(direction, [.007, 0]) is None
    assert enclosed_radius_mm(loop[:-1], [0, 0]) is None
