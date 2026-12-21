import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_delayed_mass as model


def test_causal_handoff_and_applied_mass():
    root=Path(__file__).resolve().parents[1]/"docs/physical_ai"
    doc=json.loads((root/"embodiment-behavior-clone-detour-delayed-mass-v1.json").read_text())
    fixed=model.fb.dynamics.load(*model.fit.SOURCE)
    oracle=model.fb.dynamics.load(*model.ORACLE)
    access=model.fit.access
    original=access.loaded.model.source.matched.inputs()[-2]
    controller=access.tare.beam.section_arm(original,(50,70,2.5))
    delta=access.loaded.model.yaw_delta(controller.link("base_column"),2700.)
    _,target,_=model.fit.known.hold.leg.protocol()
    for name,rows in doc["cases"].items():
        plant=access.tare.beam.section_arm(original,(50,70,int(name[0])))
        for key,row in rows.items():
            h=row["hold"]
            prior=fixed["cases"][name][key]
            m=prior["motion"]
            pos=m["motion"]["control_tick_q_rad"]
            torques=m["applied_commands_nm"]
            assert model.fb.bc._digest([pos,torques])==row["observations_sha256"]
            est=model.fit.estimate(plant,pos,torques,1/48)["estimate_kg"]
            assert row["controller_hold_kg"]==est
            assert h["initial_state"]==prior["hold"]["initial_state"]
            assert h["carried_integral_rad_s2"]==m["frozen_integral_rad_s2"]
            q,v=[np.asarray(h["initial_state"][k]) for k in ("q_rad","v_rad_s")]
            command=h["commands"][0]
            expected=access.loaded.payload.torque(controller,q,v,36*(target-q)-13.2*v+command["integral_rad_s2"],
                                                  None,delta=delta,payload_kg=est)
            np.testing.assert_allclose(np.clip(expected,-10,10),command["applied_nm"],atol=1e-13,rtol=0)
            assert model.fit.known.hold.hold.combined.windows(h["poses"],h["commands"],.001)==h["first_end_ticks"]
            assert row["comparisons"]["fixed"]["end_ticks"]==prior["hold"]["first_end_ticks"]
            assert row["comparisons"]["known_at_start"]["end_ticks"]==oracle["cases"][name][key]["hold"]["first_end_ticks"]
            if not h["release_eligible"]:
                assert len(h["commands"])==72 and h["release_state"] is None
