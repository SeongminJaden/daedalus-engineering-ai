import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_detour_acceleration as model


def test_hashes_boundaries_and_torque_round_trip():
    record=json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-acceleration-v1.json").read_text())
    original=model.structural.beam.split.model.source.matched.inputs()[-2]
    for wall,case in record["cases"].items():
        plant=model.structural.beam.section_arm(original,(50,70,int(wall[0])))
        delta=model.access.loaded.model.yaw_delta(plant.link("base_column"),2700.)
        for leg,r in case["legs"].items():
            archive=model.fb.dynamics.load(*model.SOURCES[leg])["cases"][wall]
            samples=r["samples"]
            assert len(samples)==100 and r["verified_control_boundaries"]==26
            assert [s["q_rad"] for s in samples[::4]]+[r["final_state"]["q_rad"]]==archive["motion"]["control_tick_q_rad"]
            assert r["final_state"]["v_rad_s"]==archive["arrival"]["v_rad_s"]
            assert model.fb.bc._digest(samples)==r["trace_sha256"]
            assert model.fb.bc._digest(archive["applied_commands_nm"])==r["torque_sha256"]
            for i in (0,3,4,99):
                s=samples[i]
                assert s["substep"]==i and s["command_tick"]==i//4
                tau=model.access.loaded.payload.torque(plant,*[np.asarray(s[k]) for k in ("q_rad","v_rad_s","a_rad_s2")],
                                                       None,delta=delta,payload_kg=.25)
                np.testing.assert_allclose(tau,archive["applied_commands_nm"][i//4],rtol=0,atol=1e-11)


def test_incomplete_trace_rejected():
    with pytest.raises(ValueError,match="Incomplete"):
        model.replay(None,{"cases":{"2mm":{"status":"incomplete","applied_commands_nm":[],
                                          "motion":{"control_tick_q_rad":[]}}}},"2mm")
