"""Analytical controls for radial distance to clipped triangle surfaces."""
import numpy as np
import pytest

from scripts.measure_workcell_depth import face_clearance


def test_slab_cap_can_determine_clearance():
    tri = np.array([[[.014, .004, -.004], [.014, .004, .004], [.006, -.004, 0]]])
    # At y=0 the cap edge spans z from -2 to 2 mm, with x=10 mm.
    result = face_clearance(tri, [0, 0], 0., .003)
    assert result["radius_mm"] == pytest.approx(10)
    assert result["witness_xyz_m"] == pytest.approx([.010, 0., 0.])


def test_interior_axis_hit_and_vertical_projection():
    flat = np.array([[[-.01, 0., -.01], [.01, 0., -.01], [0., 0., .01]]])
    assert face_clearance(flat, [0, 0], -.01, .01)["radius_mm"] == 0
    with pytest.raises(ValueError, match="No triangles"):
        face_clearance(flat, [0, 0], .001, .01)
    side = np.array([[[.009, 0., -.005], [.009, 0., .005], [.009, .01, 0.]]])
    assert face_clearance(side, [0, 0], .001, .008)["radius_mm"] == pytest.approx(9)


def test_intermediate_inward_vertex_changes_fixed_axis_clearance():
    tri = np.array([[[.011, 0., 0.], [.008, .005, 0.], [.011, .01, .001]]])
    assert face_clearance(tri, [0, 0], 0., .001)["radius_mm"] > 10.
    assert face_clearance(tri, [0, 0], .009, .01)["radius_mm"] > 10.
    result = face_clearance(tri, [0, 0], 0., .01)
    assert result["radius_mm"] == pytest.approx(8)
    assert result["witness_xyz_m"][1] == pytest.approx(.005)
