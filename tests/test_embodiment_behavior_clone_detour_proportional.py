import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_behavior_clone_detour_proportional as model


def test_unchanged_damped_reference():
    assert model.prior.study()==model.prior.fb.dynamics.load(*model.SOURCE)


def test_counterfactual_release_and_timeout():
    archive=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-proportional-v1.json"
    doc=json.loads(archive.read_text())
    baseline=model.prior.fb.dynamics.load(*model.SOURCE)
    for name,r in doc["trials"].items():
        original=baseline["trials"][name]
        for k in ("initial_state","carried_integral_rad_s2","first_hold_original_status"):
            assert r[k]==original[k]
        assert model.prior.destination.hold.combined.windows(r["poses"],r["commands"],.001)==r["first_end_ticks"]
        c=doc["comparisons"][name]["revised"]
        assert c["last_window"]==model.last_window(r)
        assert c["strict_both"]==(r["first_end_ticks"]["combined"] is not None)
        assert c["observed_time_s"]==(50+original["elapsed_ticks_by_stage"]["first_hold"]+len(r["commands"]))/48
        assert c["completed_time_s"]==(c["observed_time_s"] if r["release_eligible"] else None)
        assert r["min_joint_travel_margin_rad"]>0 and r["clearance"]["observed_sampled_pass"] and not r["clipped_updates"]


@pytest.mark.parametrize("gain",[float("nan"),float("inf"),-1.])
def test_invalid_gain(gain):
    with pytest.raises(ValueError):
        model.prior.destination.from_arrival(2,None,None,13.2,proportional=gain)
