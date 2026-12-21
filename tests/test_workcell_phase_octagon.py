import json

import numpy as np

from scripts.workcell_phase_octagon import ROOT, compare, grids, octagon, study


def test_octagon_keeps_pixel_axes_and_phase_order():
    view = octagon().reshape(9, 8, 25, 2)
    np.testing.assert_array_equal(view[:, :4].reshape(-1, 2), grids())
    np.testing.assert_allclose(np.linalg.norm(view[4].mean(axis=1), axis=1), .00998)
    np.testing.assert_allclose(np.diff(view[:, :4], axis=2), np.diff(view[:, 4:], axis=2), atol=1e-15)


def test_combine_before_unanimity():
    a = np.zeros((9, 8, 25))
    b = a.copy()
    b[:3, 0] = .001
    b[3:, 6] = -.001
    assert compare(a, b) == dict(cardinal=3, diagonal=6, combined=9)


def test_octagon_has_no_specificity_on_near_clear_controls():
    result = study()
    assert result == json.loads((ROOT / "workcell-phase-octagon-v1.json").read_bytes())
    assert result["totals"]["cardinal"] == dict(clear=16, missed=16)
    assert result["totals"]["diagonal"] == result["totals"]["combined"] == dict(false_alarm=16, detected=16)
    assert all((r["gap_um"] > 0) == (abs(r["signed_distance_um"]) <= 16) for r in result["rows"])
