"""Analytic section controls for fixed-centre gripper access."""
import numpy as np
import pytest

from scripts.measure_bin_rim_access import section_access


def rectangle(half_x, half_z):
    corners = np.array([[-half_x, -half_z], [half_x, -half_z],
                        [half_x, half_z], [-half_x, half_z]])
    return np.stack((corners, np.roll(corners, 1, axis=0)), axis=1)


def test_translated_opening_retains_width_but_reduces_centred_square():
    wall = rectangle(.1, .11)
    unchanged = section_access(wall, np.zeros(2))
    shifted = section_access(wall + [.004, 0], np.zeros(2))
    assert unchanged["centerline_widths_xz_mm"] == pytest.approx([200, 220])
    assert shifted["centerline_widths_xz_mm"] == pytest.approx([200, 220])
    assert unchanged["square_contact_side_mm"] == pytest.approx(200)
    assert shifted["square_contact_side_mm"] == pytest.approx(192)


def test_diagonal_corner_obstruction_missed_by_both_centrelines():
    wall = rectangle(.1, .1)
    obstacle = np.array([[[.03, .09], [.09, .03]]])
    result = section_access(np.concatenate([wall, obstacle]), np.zeros(2))
    assert result["centerline_widths_xz_mm"] == pytest.approx([200, 200])
    assert result["square_contact_side_mm"] == pytest.approx(120)
    assert result["contact_xz_m"] == pytest.approx([.06, .06])
