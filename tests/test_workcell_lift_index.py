import numpy as np
import pytest

from scripts.workcell_lift_index import indexed


def test_shared_offset_and_indexed_width():
    # A translated square. Axis-aligned starts maximize clearance.
    square = np.array([[-20., -20.], [-20., 20.], [20., -20.], [20., 20.]])
    parts = [square+[.3, 0]]*3
    parked = indexed(parts, 0)
    assert parked["passing_starts"] == 4
    assert parked["best_width_mm"] == pytest.approx(10)
    assert indexed(parts, 1)["passing_starts"] == 0


def test_asymmetric_support_shift():
    hull = np.array([[-1., 2.], [1., 2.], [1., -2.], [-1., -2.]])
    result = indexed([hull+[.3, 0], hull+[.3, 0]], 0)
    assert abs(result["lateral_shift_mm"]) == pytest.approx(.3)
    assert result["best_width_mm"] == 48.


def test_every_half_degree_cell_including_wrap():
    square = np.array([[-1., -1.], [-1., 1.], [1., -1.], [1., 1.]])
    row = indexed([square, square], .5, subdivisions=2)
    assert row["passing_starts"] == 720
    assert row["best_width_mm"] == pytest.approx(50-2*(np.cos(np.deg2rad(.5))+np.sin(np.deg2rad(.5))))
