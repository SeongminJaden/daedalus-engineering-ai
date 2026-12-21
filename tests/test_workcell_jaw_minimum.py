import json

import numpy as np

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_minimum import ANGLES, decisions, study


def test_one_command_must_cover_each_selected_direction():
    residuals = np.array([[100, 100, 101, 101], [101, 101, 100, 100]])
    assert (np.flatnonzero(decisions(residuals))+1).tolist() == [1, 2, 3, 4, 8, 12]
    assert not decisions(np.empty((0, 4))).any()


def test_no_proper_subset_preserves_fixture_decisions():
    data = study()
    assert data == json.loads((ROOT/"workcell-web-400-jaw-minimum.json").read_bytes())
    assert data["minimum_size"] == 4
    assert len(data["rows"]) == 15
    for row in data["rows"]:
        assert row["extra_accepts"] == sum(row["passes"])-29*25
        assert (row["extra_accepts"] == 0) == (len(row["angles_deg"]) == 4)
    assert {w["omitted_deg"] for w in data["witnesses"]} == set(ANGLES)
    for w in data["witnesses"]:
        failed = [a for a, e in zip(ANGLES, w["peak_by_axis_um"], strict=True) if e > 100]
        assert failed == [w["omitted_deg"]]
