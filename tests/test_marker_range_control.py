"""Detector corner order in the fixed overhead marker replay."""
import pytest

from scripts.marker_range_control import estimate_mm, planar_change


def view(corners):
    return {"ids": [17], "corners_px": corners}


def test_clockwise_quarter_turn_preserves_depth_and_rotates_heading():
    source = view([(0, 0), (32, 0), (32, 32), (0, 32)])
    rotated = view([(32, 0), (32, 32), (0, 32), (0, 0)])
    assert estimate_mm(rotated) == 1000
    assert planar_change(source, rotated, 32) == pytest.approx((0, 0, 90))


@pytest.mark.parametrize("corners", [
    [(0, 0), (0, 32), (32, 32), (32, 0)],  # reversed winding
    [(0, 0), (32, 32), (32, 0), (0, 32)],  # crossed sides
    [(0, 0), (32, 0), (8, 8), (0, 32)],    # concave
    [(0, 0), (16, 0), (32, 0), (0, 32)],   # collapsed corner
])
def test_invalid_detector_order_rejected_before_pose_transfer(corners):
    with pytest.raises(ValueError, match="convex clockwise"):
        estimate_mm(view(corners))
