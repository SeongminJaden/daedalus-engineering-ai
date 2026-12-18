import json
import pytest

from projects.manipulator import embodiment_fixture_peak_sampling as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_phase_membership_absolute_stress_and_tied_peaks():
    rows = [dict(tick=i, time_s=i/192, signed_root_normal_pa=1, tool_bend_m=0.)
            for i in range(384,768)]
    for i in (5,9):
        rows[i]["signed_root_normal_pa"] = -9
    result = study.period_samples(rows)
    assert len(result) == 7
    for row in result:
        stride = 192//row["sample_rate_hz"]
        peak = row["peaks"]["absolute_root_normal_pa"]
        assert row["sample_count"] == 384//stride
        if row["phase_ticks"] == 389%stride:
            assert peak["witness"]["tick"] == 389 and peak["shortfall"] == 0
        else:
            assert peak["shortfall"] == 8
        assert row["peaks"]["tool_bend_m"]["shortfall_fraction"] is None
    with pytest.raises(ValueError, match="consecutive"):
        study.period_samples(rows[::-1])


def test_archive_reproduces_and_each_reference_peak_is_retained_by_one_phase():
    report = study.study()
    assert report == json.loads((ROOT/"embodiment-fixture-peak-sampling-v1.json").read_bytes())
    for period in report["periods"].values():
        for metric in study.FIELDS:
            for hz in (96,48):
                misses = [r["peaks"][metric]["shortfall"] for r in period if r["sample_rate_hz"] == hz]
                assert min(misses) == 0 < max(misses)
