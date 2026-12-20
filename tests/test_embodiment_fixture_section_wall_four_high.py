from copy import deepcopy
import json
import pytest
from projects.manipulator import embodiment_fixture_section_wall_four_high as s


def inputs():
    return [s.four.recovery.ref.frozen(f"embodiment-fixture-section-wall-{name}-v1.json",sha)
            for name,sha in (("tradeoff",s.four.recovery.TRADE_SHA),("recovery-high",s.four.THREE_SHA),
                             ("four",s.LOW_SHA),("four-matched",s.MATCHED_SHA))]


def test_mislabeled_final_reading_rejected():
    trade,three,low,matched=inputs()
    with pytest.raises(ValueError,match="reading"):
        s.reconcile(trade,three,low,matched,matched)


def test_archive_new_light_selection_and_missing_interval():
    data=json.loads((s.four.recovery.ref.ROOT/"embodiment-fixture-section-wall-four-high-v1.json").read_bytes())
    args=inputs()
    reproduced=s.reconcile(*args,data)
    assert reproduced["decisions"]==data["decisions"]
    assert not data["remaining_unassessed_cases"]
    r=next(r for r in data["decisions"] if r["mass_cap_kg"]==.79 and r["nominal_cap_nm_rad"]==2050000)
    assert r["original"]==r["after_three"]==[] and r["final_both_stations"]["selected_verified"]==[[5.9,4]]
    modified=deepcopy(data)
    modified["cases"][0].update(interval_nm_rad=None,passes_resized_support=None)
    assert s.reconcile(*args,modified)["remaining_unassessed_cases"]==[[5.92,0.]]
    modified["cases"][0].update(status="sampled_joint_travel_violation")
    failed=s.reconcile(*args,modified)["recovered_station02_cases"]["4"]
    assert any(r["status"]=="failed_rigid" for r in failed)
