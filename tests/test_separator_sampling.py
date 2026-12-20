import json

import pytest

from scripts.separator_frame import diagnose
from scripts.separator_sampling import DATA, DENSE_M, NAMES, STATIONS_M, control, sample


def test_local_change_missed_by_sparse_stations():
    blob = control()
    result = sample(blob)
    assert result["sparse_pass"] == diagnose(blob)["raw_frame_pass"] is True
    assert not result["dense_pass"]
    assert sorted(set(DENSE_M)) == list(DENSE_M)
    assert set(STATIONS_M) <= set(DENSE_M) and len(DENSE_M) == 115
    row = result["cables"]["cable-4"]
    assert row["sparse_section_max_mm"] == 0
    assert row["dense_peak_x_m"] == .61 and row["axis"] == "Z"
    assert row["signed_mm"] == pytest.approx(-.6,abs=.00001)
    assert row["stations_over_limit"] == 5
    assert all(result["cables"][k]["dense_section_max_mm"] == 0 for k in NAMES if k != "cable-4")
    assert json.loads(json.dumps(result)) == json.loads((DATA/"separator-sampling-control-v1.json").read_bytes())


def test_unmodified_reference():
    result = sample((DATA/"jacket-separator-001.glb").read_bytes())
    assert result["sparse_pass"] and result["dense_pass"]
    assert all(row["dense_section_max_mm"] == 0 for row in result["cables"].values())
