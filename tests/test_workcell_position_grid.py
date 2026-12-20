import json

import numpy as np
import pytest

from scripts.workcell_position_grid import ROOT, snap, study


def test_fractional_phase_and_negative_coordinates():
    x = np.array([-38., 1., 37.]) * 1e-6
    np.testing.assert_allclose(snap(x, 40, .5) * 1e6, [-20, 20, 20])
    for pitch, phase in [(0, 0), (20, 1), (np.inf, .5)]:
        with pytest.raises(ValueError):
            snap(x, pitch, phase)


def test_grid_phase_reverses_all_pin_decisions_on_closed_meshes():
    result = study()
    assert result == json.loads((ROOT / "workcell-position-grid-v1.json").read_bytes())
    rows = result["trials"]
    assert [r["guaranteed_positive"] for r in rows] == [36, 36, 0, 0, 0, 0]
    assert [r["closed_and_clear"] for r in rows] == [36, 36, 36, 0, 0, 0]
    for r in rows:
        assert r["closed"] == 36
        assert len(r["blocked"]) + r["closed_and_clear"] == 36
        assert r["max_gap_change_um"] <= r["projected_bound_um"]
