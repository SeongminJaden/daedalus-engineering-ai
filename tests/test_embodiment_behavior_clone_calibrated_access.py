import json

import pytest
from projects.manipulator import embodiment_behavior_clone_calibrated_access as m


def read_archive():
    data = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-calibrated-access-v1.json").read_text())
    m.fb.bc.verify(data)
    return data


def test_frozen_inputs_hold_and_actuator_checks():
    data = read_archive()
    source = m.fb.dynamics.load(m.SOURCE,data["source_sha256"])
    arm = m.bracket.model.source.matched.inputs()[-2]
    access = m.fb.dynamics.load(m.bracket.loaded.settle.replay.SOURCE,m.bracket.loaded.settle.replay.SOURCE_SHA)
    for name, mass in zip(("low","high"),source["proposed_controller_masses_kg"],strict=True):
        trial = data["cases"][name]
        assert trial["controller_payload_kg"] == mass
        case = trial["loaded"]
        assert case["approach"]["termination"] == "complete" and len(case["approach"]["trace"]) == 97
        assert all(p["clipped_updates"] == 0 and p["clearance"]["observed_sampled_pass"] for p in (case["approach"],case["hold"]))
        assert m.check_hold(arm,access["routes"]["direct"]["knots_rad"][-1],trial) == trial["verification"]


def test_failed_phase_cannot_release():
    failed = {"loaded":{"hold":None}}
    assert not m.check_hold(None,None,failed)["eligible"]
    failed["loaded"]["release_state"] = {}
    with pytest.raises(ValueError,match="cannot release"):
        m.check_hold(None,None,failed)
