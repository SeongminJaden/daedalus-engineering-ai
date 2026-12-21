import json
from pathlib import Path

import numpy as np
import pytest
from core.assembly import gravity_vector,joint_torques
from projects.manipulator import embodiment_behavior_clone_detour_payload as model


def test_nominal_controls_and_plant_only_mismatch():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-payload-v1.json"
    record=json.loads(path.read_text())
    out=model.fb.dynamics.load(*model.structural.SOURCES["outbound"])
    first=model.fb.dynamics.load(*model.structural.SOURCES["first_hold"])
    base=model.structural.replay.structural.beam.split.model.source.matched.inputs()[-2]
    for name,trials in record["cases"].items():
        assert set(trials)=={"225","250","275"}
        assert trials["250"]["motion"]==out["cases"][name]
        assert trials["250"]["hold"]==first["cases"][name]
        plant=model.structural.replay.structural.beam.section_arm(base,(50,70,int(name[0])))
        for key,case in trials.items():
            motion,hold=case["motion"],case["hold"]
            assert motion["initial_state"]==trials["250"]["motion"]["initial_state"]
            assert motion["first_motion_applied_nm"]==trials["250"]["motion"]["first_motion_applied_nm"]
            if key!="250":
                assert motion["arrival"]["q_rad"]!=trials["250"]["motion"]["arrival"]["q_rad"]
            if hold["status"]=="unreached":
                assert motion["status"]!="complete"
                continue
            cmd=hold["commands"][0]
            static=joint_torques(plant,hold["poses"][0]["q_rad"],2700.,tip_force_n=gravity_vector()*case["plant_payload_kg"])
            np.testing.assert_allclose(cmd["channel_residual_nm"],(np.array(cmd["applied_nm"])-static)[1:3],atol=1e-13,rtol=0)
            assert hold["first_end_ticks"]==model.hold.hold.combined.windows(hold["poses"],hold["commands"],.001)
            if not hold["release_eligible"]:
                assert hold["release_state"] is None


@pytest.mark.parametrize("mass",[-1.,float("nan"),float("inf")])
def test_invalid_payload(mass):
    for run in (model.hold.leg.run,model.hold.run):
        with pytest.raises(ValueError):
            run(2,plant_payload_kg=mass)
