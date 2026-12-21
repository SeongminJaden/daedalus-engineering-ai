import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_two_destination as model


def test_return_handoff_actual_limits_and_release_clock():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-two-destination-v1.json"
    doc=json.loads(path.read_text())
    source=model.fb.dynamics.load(*model.SOURCE)
    access=model.dest.hold.access
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],(50,70,2.5))
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
    target=np.array(source["target_q_rad"])
    for name,rows in doc["cases"].items():
        for key,r in rows.items():
            prior=source["cases"][name][key]
            m,h=prior["motion"],r["hold"]
            assert all(h["initial_state"][k]==m["arrival"][k] for k in ("q_rad","v_rad_s"))
            assert h["carried_integral_rad_s2"]==m["frozen_integral_rad_s2"]
            assert h["first_end_ticks"]==model.dest.hold.combined.windows(h["poses"],h["commands"],.001)
            assert r["observed_time_s"]==(50+m["release_tick"]+len(h["commands"]))/48
            assert r["completed_time_s"]==(r["observed_time_s"] if h["release_eligible"] else None)
            q,v=(np.array(h["initial_state"][k]) for k in ("q_rad","v_rad_s"))
            cmd=h["commands"][0]
            tau=access.loaded.payload.torque(arm,q,v,39.6*(target-q)-13.2*v+cmd["integral_rad_s2"],
                    None,delta=delta,payload_kg=prior["controller_payload_kg"])
            np.testing.assert_allclose(cmd["applied_nm"],np.clip(tau,-10.,10.),atol=1e-13,rtol=0)
            assert h["clipped_updates"]==0 and h["min_joint_travel_margin_rad"]>0 and h["clearance"]["observed_sampled_pass"]
