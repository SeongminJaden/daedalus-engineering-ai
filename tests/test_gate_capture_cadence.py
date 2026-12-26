import pytest

from scripts import study_gate_capture_cadence as study


def test_missing_reference_is_rejected():
    with pytest.raises(ValueError, match="Incomplete"):
        study.summarize([dict(tick=0, newly_occluded=0)])


def test_phase_changes_peak_estimate():
    report = study.audit()
    assert report["reference_peak"] == 35
    rows = [r for r in report["schedules"] if r["rate_hz"] == 5]
    assert [r["peak_newly_occluded"] for r in rows] == [20, 24]
    assert all(r["peak_newly_occluded"] <= report["reference_peak"] for r in report["schedules"])
