import json

import numpy as np
import pytest

from scripts.workcell_jaw_center import ROOT
from scripts.workcell_jaw_resolution import disk, fine, study


def test_fine_search_matches_exhaustive_distances():
    jaws, pins = disk(6)+[12, 9], disk(4)
    j, p = fine(jaws, pins)
    expected = np.linalg.norm(jaws[:, None]-pins, axis=2).min()
    assert np.linalg.norm(j-p) == pytest.approx(expected)
    with pytest.raises(ValueError):
        fine(jaws, pins[:0])


def test_continuous_bounds_and_grid_witnesses():
    d = study()
    saved = json.loads((ROOT/"workcell-web-400-jaw-resolution.json").read_bytes())
    assert d["parent_sha256"] == saved["parent_sha256"]
    assert len(d["rows"]) == 4
    for row, prior in zip(d["rows"], saved["rows"], strict=True):
        assert row["name"] == prior["name"]
        assert row["lower_um"] == pytest.approx(prior["lower_um"], abs=.00002)
        assert row["fine_travel_um"] == prior["fine_travel_um"]
        assert not row["continuous_pass"] and not row["fine_pass"]
        distance = np.linalg.norm(np.subtract(row["continuous_jaw_um"], row["continuous_pin_um"]))
        assert 80 < row["lower_um"] <= distance+10 <= row["upper_um"] < row["fine_travel_um"]
