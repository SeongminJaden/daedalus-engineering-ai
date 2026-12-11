import numpy as np
import pytest
import trimesh

from scripts.measure_bin_yaw_clearance import contact_side


@pytest.mark.parametrize("angle", [-12., 0., .1, 12.])
def test_rotated_square_in_ideal_opening(angle):
    walls = []
    center = np.array([.6, -.62])
    for axis in (0, 2):
        for sign in (-1, 1):
            size = [.24, .08, .24]
            size[axis] = .006
            mesh = trimesh.creation.box(size)
            origin = np.array([center[0], .8, center[1]])
            origin[axis] += sign * .117
            mesh.apply_translation(origin)
            walls.append(mesh.triangles)
    theta = np.deg2rad(angle)
    expected_mm = 228 / (abs(np.cos(theta)) + abs(np.sin(theta)))
    assert contact_side(np.concatenate(walls), center, angle) == pytest.approx(expected_mm)
