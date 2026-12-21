import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_behavior_clone_detour_damping as model


def test_default_simulation_still_reproduces_frozen_controls():
    archived=model.hold.hold.fb.dynamics.load(*model.prior.BASELINE)
    assert model.hold.study()==archived


def test_limiter_and_trial_gate():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-damping-v1.json"
    record=json.loads(path.read_text())
    window=record["comparisons"]["3mm"]["baseline"]["last_window"]
    assert window["speed_failed"]==[60] and not window["position_failed"] and not window["residual_failed"]
    for name,r in record["cases"].items():
        comparison=record["comparisons"][name]["damping_trial"]
        assert model.last_window(r)==comparison["last_window"]
        first=model.hold.hold.combined.windows(r["poses"],r["commands"],.001)
        assert first==r["first_end_ticks"]
        assert r["release_eligible"]==(first["combined"] is not None)
        assert r["min_joint_travel_margin_rad"]>0 and r["clipped_updates"]==0
        assert r["clearance"]["observed_sampled_pass"]


@pytest.mark.parametrize("damping",[-1.,float("nan"),float("inf")])
def test_invalid_damping_rejected(damping):
    with pytest.raises(ValueError):
        model.hold.run(2,damping=damping)
