import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_known_payload as model


def test_paired_initial_states_and_actual_controller_mass():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-known-payload-v1.json"
    doc=json.loads(p.read_text())
    archive=model.baseline.fb.dynamics.load(*model.SOURCE)
    access=model.hold.hold.access
    original=access.loaded.model.source.matched.inputs()[-2]
    controller=access.tare.beam.section_arm(original,(50,70,2.5))
    delta=access.loaded.model.yaw_delta(controller.link("base_column"),2700.)
    start,target,_=model.hold.leg.protocol()
    for name,rows in doc["cases"].items():
        for grams,row in rows.items():
            old=archive["cases"][name][grams]
            motion,hold=row["motion"],row["hold"]
            assert old["hold"]["status"]==row["prior_status"]=="budget_exhausted"
            assert motion["initial_state"]==old["motion"]["initial_state"]
            mass=int(grams)/1000
            for state, goal, damping, integral, torque in (
                (motion["initial_state"],start,12.,motion["frozen_integral_rad_s2"],motion["first_motion_applied_nm"]),
                (hold["initial_state"],target,13.2,hold["commands"][0]["integral_rad_s2"],hold["commands"][0]["applied_nm"])):
                q,v=[np.array(state[k]) for k in ("q_rad","v_rad_s")]
                a=36*(goal-q)-damping*v+integral
                expected=access.loaded.payload.torque(controller,q,v,a,None,delta=delta,payload_kg=mass)
                np.testing.assert_allclose(torque,np.clip(expected,-10.,10.),rtol=0,atol=1e-13)
            assert hold["first_end_ticks"]==model.hold.hold.combined.windows(hold["poses"],hold["commands"],.001)
            assert hold["release_eligible"]==(hold["release_state"] is not None)


@pytest.mark.parametrize("bad",[-1.,float("nan"),float("inf")])
def test_invalid_controller_mass(bad):
    for run in (model.hold.run,model.hold.leg.run):
        with pytest.raises(ValueError):
            run(2,controller_payload_kg=bad)
