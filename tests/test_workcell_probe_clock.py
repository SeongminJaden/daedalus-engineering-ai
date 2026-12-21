import json
from pathlib import Path

import pytest

from scripts.workcell_probe_clock import classify, study, trial


def test_archive_and_visibility():
    path = Path(__file__).parents[1]/"docs/physical_ai/workcell-web-400-probe-clock.json"
    data = study()
    assert data==json.loads(path.read_text())
    for row in data["cases"]:
        a,b = row["central_actual_ms"]
        assert b-a==pytest.approx(row["max_gap_ms"])
        assert row["identical_samples"]==(a<=-1 and b>=1)
        if row["interruption_visible_all_phases"]:
            assert row["bounded_split_label"]=="short"
            assert row["bounded_full_label"]=="dwell"
        else:
            assert row["nominal_split_label"]=="dwell"
            assert row["bounded_split_label"]==row["bounded_full_label"]=="unknown"


def test_open_break_equality_and_strict_bound():
    assert trial(56.92,1250,.2)["identical_samples"]
    assert not trial(56.92,1251,.2)["identical_samples"]
    with pytest.raises(ValueError):
        trial(56.92,1000,.5)


def test_duration_bounds_both_directions():
    positive = [(i*1.005,True) for i in range(41)]
    negative = [(0,False),(39.8,False)]
    assert classify(positive)=="dwell" and classify(negative)=="short"
    for data in (positive,negative):
        assert classify(data,error_ms=.15)=="unknown"
        with pytest.raises(ValueError):
            classify(data,error_ms=-1)
