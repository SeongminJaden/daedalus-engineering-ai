import json

import numpy as np
import pytest

from scripts.workcell_jaw_center import AXES, ROOT, fit, verify_window


def test_shifted_symmetric_target():
    shift = [-.25, .125]
    result = fit(AXES @ shift)
    np.testing.assert_allclose(result["shift_xz_mm"], shift)
    assert result["peak_mm"] == 0
    with pytest.raises(ValueError):
        fit(AXES @ [.5, .25])


def test_window_must_preserve_both_edges():
    faces = np.array([[[x, 770, -3], [x, 770, 3], [x, 780, 0]] for x in (-19., 19.)])
    verify_window(faces, 0.)
    wings = np.array([[[x, 770, 12], [x, 770, 13], [x, 780, 12]] for x in (-20., 20.)])
    with pytest.raises(ValueError):
        verify_window(np.vstack([faces, wings]), 0.)


def test_independent_bound_for_worst_export():
    row = json.loads((ROOT/"workcell-web-400-jaw-angles.json").read_text())["export"]["contacts"]["bushing-1-7"]
    x, diag, z, back = [row[f"{angle}deg_24mm"] for angle in (0, 45, 90, 135)]
    # Translation cancels from x - z + sqrt(2)*back. Triangle inequality
    # gives a lower bound on the maximum absolute residual.
    lower = abs(x-z+np.sqrt(2)*back)/(2+np.sqrt(2))
    assert lower > .1596
    assert fit([x, diag, z, back])["peak_mm"] == pytest.approx(lower, abs=1e-8)
