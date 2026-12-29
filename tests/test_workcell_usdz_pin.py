import numpy as np
import pytest

from scripts.check_workcell_usdz_pin import clearance


def test_parallel_wall_and_tilt():
    # A 20 mm high flat wall at X=10 mm, spanning the closest approach.
    vertices = np.array([[10., -10, -5], [10., -10, 5], [10., 10, 5], [10., 10, -5]]) / 1000
    faces = [[0, 1, 2], [0, 2, 3]]
    for tilt in (0, .05, .2):
        t = np.deg2rad(tilt)
        expected = 10000*(np.cos(t) - np.sin(t)) - 9980
        for az in (0, 180):
            assert clearance(vertices, faces, np.zeros(3), tilt, az) == pytest.approx(expected)


def test_axis_through_triangle_is_unresolved():
    points = np.array([[-1., 0, -1], [1., 0, -1], [0., 0, 1]])
    with pytest.raises(ValueError, match="axis"):
        clearance(points, [[0, 1, 2]], np.zeros(3), 0, 0)
