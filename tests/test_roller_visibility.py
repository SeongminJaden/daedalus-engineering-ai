"""Analytic orthographic depth and projected area controls."""
import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map


def test_front_surface_changes_with_view_direction():
    near, far = trimesh.creation.box([.004, .002, .004]), trimesh.creation.box([.004, .002, .004])
    near.apply_translation([0, .002, 0])
    far.apply_translation([0, -.002, 0])
    parts = [("near", near), ("far", far)]
    for toward, owner in [(1, "near"), (-1, "far")]:
        depth, names = depth_map(parts, [0, 0, 0], 1, toward, .001, (8, 8))
        mask = np.isfinite(depth)
        assert mask.sum() == 16
        assert np.allclose(depth[mask], .003)
        assert np.all(names[mask] == owner)
        reverse, _ = depth_map(parts[::-1], [0, 0, 0], 1, toward, .001, (8, 8))
        assert np.array_equal(reverse, depth)


def test_both_depth_and_attribution_preserve_occluded_pin_control():
    rail = trimesh.creation.box([.02, .02, .001])
    rail.apply_translation([0, 0, .003])
    pin = trimesh.creation.box([.005, .005, .001])
    full, names = depth_map([("pin", pin), ("rail", rail)], [0, 0, 0], 2, 1, .001, (8, 8))
    removed, _ = depth_map([("rail", rail)], [0, 0, 0], 2, 1, .001, (8, 8))
    assert np.all(names == "rail") and np.array_equal(full, removed)
