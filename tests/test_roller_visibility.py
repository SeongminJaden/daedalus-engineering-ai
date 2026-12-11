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


def test_subpixel_phases_match_direct_rays():
    from scripts.measure_roller_visibility import phase_counts

    plate = trimesh.creation.box([.0038, .001, .0014])
    parts = [("pin", plate)]
    n, pitch, shape = 3, .001, (6, 4)
    fine, _ = depth_map(parts, [0, 0, 0], 1, 1, pitch / n, np.multiply(shape, n))
    for r in range(n):
        for c in range(n):
            target = [((c + .5) / n - .5) * pitch, 0, (.5 - (r + .5) / n) * pitch]
            coarse, _ = depth_map(parts, target, 1, 1, pitch, shape)
            assert np.array_equal(np.isfinite(coarse), np.isfinite(fine[r::n, c::n]))
    mask = np.eye(4, dtype=bool)
    assert phase_counts(mask, 1)["phases_2x2"] == 0
    mask[:2, :2] = True
    assert phase_counts(mask, 1)["phases_2x2"] == 1
