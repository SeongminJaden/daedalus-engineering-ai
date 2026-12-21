import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_two_return as model


def test_return_continuity_and_fitted_torque():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-two-return-v1.json"
    doc=json.loads(path.read_text())
    releases=model.fb.dynamics.load(*model.SOURCE)["cases"]
    access=model.leg.hold.access
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],(50,70,2.5))
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
    start,target,_=model.leg.protocol()
    for wall,cases in doc["cases"].items():
        for key,row in cases.items():
            r=row["motion"]
            src=releases[wall][key]
            assert r["initial_state"]==src["hold"]["release_state"]
            assert r["frozen_integral_rad_s2"]==src["hold"]["final_integral_rad_s2"]
            assert r["last_hold_applied_nm"]==src["hold"]["commands"][-1]["applied_nm"]
            q,v=[np.asarray(r["initial_state"][k]) for k in ("q_rad","v_rad_s")]
            expected=access.loaded.payload.torque(arm,q,v,36*(start-q)-12*v+r["frozen_integral_rad_s2"],
                         None,delta=delta,payload_kg=src["controller_mass_kg"])
            np.testing.assert_allclose(np.clip(expected,-10.,10.),r["applied_commands_nm"][0],rtol=0,atol=1e-13)
            assert r["status"]=="complete" and len(r["applied_commands_nm"])==25
            assert r["arrival"]["q_rad"]==r["motion"]["control_tick_q_rad"][-1]
            assert r["arrival"]["tcp_speed_m_s"]==r["motion"]["trace"][-1]["speed_m_s"]
            assert r["control_tick_travel_margin_rad"]>0 and r["motion"]["clearance"]["observed_sampled_pass"]
            assert not r["motion"]["clipped_updates"]
