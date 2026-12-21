import json

import numpy as np
import pytest

from scripts.workcell_cable_dwell import ROOT, label, study


def test_closed_endpoint_and_phase_fraction():
    exact = label([[0, 1]], 4)
    assert (exact["min_hits"], exact["max_hits"], exact["phase_fraction"]) == (4, 5, 0)
    phases = (np.arange(10000)+.5)/10000
    for start, end in ((2.1582533910097856, 2.24218959157808), (0., .0636)):
        hits = np.floor(end*50-phases)-np.ceil(start*50-phases)+1
        assert label([[start, end]], 50)["phase_fraction"] == pytest.approx(np.mean(hits >= 5), abs=.0001)


def test_height_separation_does_not_erase_contact():
    d = study()
    assert d == json.loads((ROOT/"workcell-web-cable-dwell.json").read_bytes())
    assert d["min_period_exclusive_ms"] < 1000/60 <= d["max_period_inclusive_ms"]
    for row in d["rows"]["60"].values():
        assert row["-100"]["min_hits"] >= 5 and row["100"]["max_hits"] < 5
        assert not row["500"]["contact"]
    assert d["rows"]["60"]["job_400"]["100"]["contact"]
    assert d["rows"]["100"]["job_400"]["100"]["min_hits"] >= 5
