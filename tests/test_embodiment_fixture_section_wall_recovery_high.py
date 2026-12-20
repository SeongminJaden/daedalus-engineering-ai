import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_recovery_high as s


def inputs():
    files=(("tradeoff",s.recovery.TRADE_SHA),("recovery",s.LOW_SHA),("recovery-matched",s.MATCHED_SHA))
    return [s.recovery.ref.frozen(f"embodiment-fixture-section-wall-{name}-v1.json",sha) for name,sha in files]


def test_reject_mislabeled_and_duplicate_replays():
    trade,low,matched=inputs()
    with pytest.raises(ValueError,match="sizing evidence"):
        s.reconcile(trade,low,matched,matched)
    low["cases"][1]["velocity_phase"]=0.
    with pytest.raises(ValueError,match="phases"):
        s.reconcile(trade,low,matched,matched)


def test_revised_selection_preserves_provisional_controls_and_unrelated_unknowns():
    trade,low,matched=inputs()
    archived=json.loads((s.recovery.ref.ROOT/"embodiment-fixture-section-wall-recovery-high-v1.json").read_bytes())
    result=s.reconcile(trade,low,matched,archived)
    assert result["decisions"]==archived["decisions"] and len(result["recovered_intervals"])==6
    assert not result["remaining_unassessed_cases"]
    decisions={(r["mass_cap_kg"],r["nominal_cap_nm_rad"]):r for r in result["decisions"]}
    r=decisions[.81,2070000.]
    assert r["previous_both_stations"]["selected_verified"]==[[6.1,3]]
    assert r["revised_both_stations"]["selected_verified"]==[[5.9,3]]
    assert not decisions[.79,2050000.]["revised_both_stations"]["selected_verified"]
    archived["cases"][0]["interval_nm_rad"][1]=archived["nominal_nm_rad"]-1
    with pytest.raises(ValueError,match="verdict"):
        s.reconcile(trade,low,matched,archived)
