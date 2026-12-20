import json
import pytest

from projects.manipulator import embodiment_fixture_section_wall_four_matched as s


def prior():
    return s.four.recovery.ref.frozen("embodiment-fixture-section-wall-four-v1.json",s.LOW_SHA)


def test_wrong_schedule_and_repeated_reading_rejected():
    low=prior()
    with pytest.raises(ValueError,match="four-update"):
        s.reconcile(low,dict(low,updates=3))
    with pytest.raises(ValueError,match="mislabeled"):
        s.reconcile(low,low)


def test_four_qualification_inventory():
    data=json.loads((s.four.recovery.ref.ROOT/"embodiment-fixture-section-wall-four-matched-v1.json").read_bytes())
    result=s.reconcile(prior(),data)
    assert result["remaining_unassessed_cases"]==[(5.92,0.),(5.92,.5)]
    assert data["remaining_unassessed_cases"]==[[5.92,0.],[5.92,.5]]
    assert data["assessed_support_verdicts"]==result["assessed_support_verdicts"]
    assert len(data["assessed_support_verdicts"])==4 and all(r["passes"] for r in data["assessed_support_verdicts"])
    for r in data["cases"]:
        assert r["archived_metrics_and_peaks_verified"] and r["sample_count"]==768
        assert r["resized_peaks"]["displacement_m"]["displacement_m"]<=data["budget_m"]
        assert r["effective_margin_nm_rad"]>=data["required_effective_margin_nm_rad"]
