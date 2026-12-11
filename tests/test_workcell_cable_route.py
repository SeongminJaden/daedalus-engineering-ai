"""Controls for fixed-window projected cable-gap sampling."""
import numpy as np
import pytest
import trimesh

from scripts.measure_workcell_cable_route import sweep, summary


def test_local_narrowing_away_from_original_stations():
    # One cable moves 1 mm toward its neighbour between x=.36 and .38.
    pieces = []
    for i in range(8):
        for left, right in ((0., .36), (.36, .38), (.38, 1.15)):
            strip = trimesh.creation.box([right - left, .006, .006])
            dz = .001 if i == 0 and left == .36 else 0.
            strip.apply_translation([(left + right) / 2, .758, .04 + .009 * i + dz])
            pieces.append(strip)
    rows = sweep(trimesh.util.concatenate(pieces), [150, 370, 575, 1000])
    assert all(r["interval_count"] == 8 for r in rows)
    assert np.allclose(rows[0]["gaps_mm"], 3.)
    assert summary(rows)["minimum_gap_mm"] == pytest.approx(2.)
    assert summary(rows)["minimum_x_mm"] == 370
    with pytest.raises(ValueError, match="eight separate"):
        summary([dict(interval_count=7, x_mm=370, gaps_mm=[3.] * 6)])
