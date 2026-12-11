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


def test_radial_extent_detects_oversize_corner_on_an_enclosing_section():
    from scripts.measure_workcell_pin_profiles import radial_bounds_mm

    loop = np.array([[-.006, -.006], [.006, -.006], [.006, .006], [-.006, .006], [-.006, -.006]])
    assert radial_bounds_mm(loop, [0, 0]) == pytest.approx((6, 6 * np.sqrt(2)))
    assert radial_bounds_mm(loop[:-1], [0, 0]) is None


def test_translated_axis_witness_uses_one_axis_for_all_stations():
    from scripts.measure_workcell_pin_profiles import translated_axis_check

    angles = np.arange(32) * 2 * np.pi / 32
    circle = .006 * np.column_stack((np.cos(angles), np.sin(angles)))
    circle = np.vstack((circle, circle[0])) + [.0008, -.0004]
    fit = translated_axis_check([circle] * 3, [0, 0], 5.75, 6.25)
    assert fit["status"] == "feasible_at_witness"
    assert fit["translation_xy_mm"] == pytest.approx([.8, -.4])
    displaced = translated_axis_check([circle, circle, circle + [.001, 0]], [0, 0], 5.75, 6.25)
    assert displaced["status"] == "impossible_by_diameter"
    assert displaced["diameter_lower_bound_mm"] == pytest.approx(13)


def test_acute_triangle_can_rule_out_a_disk_even_when_every_pair_fits():
    from scripts.measure_workcell_pin_profiles import translated_axis_check

    angles = np.arange(3) * 2 * np.pi / 3
    vertices = .0065 * np.column_stack((np.cos(angles), np.sin(angles)))
    loop = np.vstack((vertices, vertices[0]))
    result = translated_axis_check([loop] * 3, [0, 0], 3, 6.25)
    assert result["diameter_lower_bound_mm"] < 12.5
    assert result["required_outer_radius_lower_bound_mm"] == pytest.approx(6.5)
    assert result["status"] == "impossible_by_three_points"
