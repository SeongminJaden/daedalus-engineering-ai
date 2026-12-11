"""Analytic controls for contact between a centred square and a clipped triangle."""
import numpy as np
import pytest

from scripts.measure_bin_rim_sweep import sweep


def test_sloping_obstruction_between_planes_and_floor_clip():
    # Wall moves inward as the square descends. With a 100 mm half-width
    # contact occurs halfway up. Stopping at y=0.03 excludes that contact.
    triangles = np.array([[[.09, 0., -.02], [.11, .04, -.02], [.11, .04, .02]]])
    contact = sweep(triangles, [0, 0], floor=.01, side=.2)
    assert contact["square_contact_side_mm"] == pytest.approx(190.)
    assert contact["first_contact_for_test_side"]["xyz_m"][1] == pytest.approx(.02)
    clear = sweep(triangles, [0, 0], floor=.03, side=.2)
    assert clear["square_contact_side_mm"] == pytest.approx(210.)
    assert clear["first_contact_for_test_side"] is None


def test_overhead_face_covers_center_without_any_edge_crossing_it():
    triangles = np.array([[[-.05, .15, -.04], [.05, .15, -.04], [0., .15, .06]]])
    result = sweep(triangles, [0, 0], floor=0., side=.08)
    assert result["square_contact_side_mm"] == pytest.approx(0.)
    assert result["first_contact_for_test_side"]["xyz_m"][1] == pytest.approx(.15)


def test_rotated_edge_on_face_has_finite_clearance():
    triangles = np.array([[[.09, 0., -.05], [.09, .04, -.02], [.09, .03, .05]]])
    theta = np.radians(.1)
    rot = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
    triangles[:, :, [0, 2]] = triangles[:, :, [0, 2]] @ rot
    result = sweep(triangles, [0, 0], floor=0., side=.2)
    assert 179 < result["square_contact_side_mm"] < 181
    assert result["first_contact_for_test_side"] is not None
