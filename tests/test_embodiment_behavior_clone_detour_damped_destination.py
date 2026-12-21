import json
from pathlib import Path

from projects.manipulator import embodiment_behavior_clone_detour_damped_destination as model


def test_original_study_reproduced():
    assert model.destination.study()==model.fb.dynamics.load(*model.structural.SOURCES["destination"])


def test_revised_arrivals_windows_and_elapsed_times():
    archive=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-damped-destination-v1.json"
    data=json.loads(archive.read_text())
    returns=model.fb.dynamics.load(*model.SOURCE)
    for name,r in data["trials"].items():
        leg=returns["cases"][name]
        assert all(r["initial_state"][k]==leg["arrival"][k] for k in ("q_rad","v_rad_s"))
        assert r["carried_integral_rad_s2"]==leg["frozen_integral_rad_s2"]
        assert model.destination.hold.combined.windows(r["poses"],r["commands"],.001)==r["first_end_ticks"]
        assert r["clipped_updates"]==0 and r["min_joint_travel_margin_rad"]>0 and r["clearance"]["observed_sampled_pass"]
        c=data["comparisons"][name]
        assert c["revised_both_strict"]==(r["first_end_ticks"]["combined"] is not None)
        assert c["revised_observed_time_s"]==(50+leg["release_tick"]+len(r["commands"]))/48
        assert c["revised_completed_time_s"]==(c["revised_observed_time_s"] if r["release_eligible"] else None)
