"""Exact static pitch controls for three independently positioned support crowns."""
import numpy as np
import pytest

from scripts.measure_roller_platen_pitch import equilibrium, lane_points


def points(heights):
    return [np.array([[x, y, -.2]]) for x, y in zip([-.05, 0., .05], heights)]


def test_flat_and_linear_pitch():
    flat = equilibrium(points([.8, .8, .8]), 0.)
    assert flat["pitch_deg"] == 0
    assert flat["gaps_mm"] == pytest.approx([0., 0., 0.])
    slope = .02
    ramp = equilibrium(points([.799, .797, .801]), 0.)
    assert np.tan(np.radians(ramp["pitch_deg"])) == pytest.approx(slope)
    assert ramp["gaps_mm"] == pytest.approx([0., 3., 0.])
    assert ramp["lowering_from_level_mm"] == pytest.approx(1.)


def test_neutral_central_point_and_unsupported_capped_pitch():
    high = equilibrium(points([.799, .8, .799]), 0.)
    assert high["pitch_deg"] == 0
    lo, hi = high["certified_optimal_pitch_interval_deg"]
    assert lo < 0 < hi and high["gaps_mm"] == pytest.approx([1., 0., 1.])
    with pytest.raises(ValueError, match="stop or applied moment"):
        equilibrium(points([.795, .8, .805]), 0.)


def test_clipping_removes_peak_beyond_platen_edge():
    tri = np.array([[[0., .8, -.2], [.05, .81, -.2], [0., .8, -.25]]])
    vertices = lane_points(tri, 0)
    assert vertices[:, 0].max() == pytest.approx(.025)
    assert vertices[:, 1].max() == pytest.approx(.805)
