import json

import numpy as np
import pytest
import trimesh

from scripts.workcell_probe_registration import ROOT, sample, study, summarize


def test_offsets_use_source_center_and_micrometers():
    x0 = .015*np.cos(np.pi/16)
    def ridge(start):
        return trimesh.Trimesh(vertices=[[x, abs(x-x0), z] for x in (start, x0, .04) for z in (-.04, .04)],
                               faces=[[0, 1, 2], [2, 1, 3], [2, 3, 4], [4, 5, 3]], process=False)
    data = sample(ridge(-.04), ridge(-.05), 0)
    expected = np.degrees(np.arctan([.8, .4, 0, .4, .8]))
    np.testing.assert_allclose(data[:, 0, 0], np.repeat(expected, 5), atol=1e-8)


def test_incomplete_grid_and_threshold():
    grid = np.full((25, 4, 18), 5.)
    assert summarize(grid)["above_by_span"] == [0]*4
    grid[0, 0, 0] = np.nan
    for invalid in (grid, grid[1:]):
        with pytest.raises(ValueError, match="Incomplete"):
            summarize(invalid)
    with pytest.raises(ValueError, match="WEB 400"):
        study(ROOT / "complex-workcell-001.glb")


def test_registration_archive():
    r = json.loads((ROOT / "workcell-probe-registration-v1.json").read_text())
    a, b = r["sites"]
    assert a["min_deg"] > 6.5 and a["above_by_offset"] == [72]*25
    assert b["above_by_span"] == [390, 450, 450, 189]
    for row in (a, b):
        assert sum(row["above_by_span"]) == sum(row["above_by_offset"])
        assert row["source_max_deg"] == 0
        assert row["min_deg"] == min(row["minimum_by_span_deg"])
