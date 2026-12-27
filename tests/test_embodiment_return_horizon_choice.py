import pytest
from projects.manipulator import embodiment_return_horizon_choice as study


def test_tradeoff_filtered_by_registered_gates_and_horizon():
    report=study.audit()
    assert report["raw_tradeoff_frontier"]==["3.6","3.66"]
    assert report["qualified_frontier"]==["3.66"] and report["first_return_selection"]=="3.66"
    light,heavy=report["rows"].values()
    assert light["stress_margin_pa"]<0<heavy["stress_margin_pa"]
    assert light["measured_following_relay"] is None
    assert heavy["measured_following_relay"]["physical_pass"]
    assert not heavy["measured_following_relay"]["within_prefix_budget"]
    assert heavy["conditional_second_return"]["physical_pass"] and not heavy["conditional_second_return"]["operational_credit"]
    assert report["full_batch_selection"] is None and all(row["full_batch_rms_nm"] is None for row in (light,heavy))


def test_mismatched_clock_refused(monkeypatch):
    original=study.io.read
    def substitute(root,ref):
        data=original(root,ref)
        if ref==study.PINS[1]:
            data["protocol"]["ticks"]=64
        return data
    monkeypatch.setattr(study.io,"read",substitute)
    with pytest.raises(ValueError,match="clocks or limits"):
        study.audit()


def test_dominance_ties_and_missing_qualification():
    assert study.frontier({})==[]
    assert study.frontier({"a":{"mass":1,"stress":2},"b":{"mass":1,"stress":2},"c":{"mass":2,"stress":2}})==["a","b"]
