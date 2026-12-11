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


def test_rigid_comb_has_to_share_one_offset_across_blades():
    from scripts.measure_cable_comb import fit

    # Two equal gaps admit 3 mm blades separately, but their midpoints
    # are 8 mm apart and the test head holds its blades 9 mm apart.
    report = fit([[10, 12], [2, 7], [-3, -1]], np.array([8.5, -.5]))
    assert report["max_independent_common_width_mm"] == pytest.approx(3)
    assert report["max_rigid_width_mm"] == pytest.approx(2)
    assert report["best_rigid_shift_mm"] == pytest.approx(.5)


def test_pitch_window_includes_tangency_and_rejects_oversize_blades():
    from scripts.measure_cable_comb import pitch_window

    walls = [[10, 12], [2, 7], [-3, -1]]
    assert pitch_window(walls, 3) == pytest.approx([8, 8])
    assert pitch_window(walls, 2) == pytest.approx([7, 9])
    assert pitch_window(walls, 3.01) is None
