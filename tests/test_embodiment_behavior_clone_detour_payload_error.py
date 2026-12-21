import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_payload_error as model


def archive():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-payload-error-v1.json"
    return json.loads(path.read_text())


def test_full_cross_and_paired_starts():
    controls=model.fb.dynamics.load(*model.SOURCE)["cases"]
    for wall,rows in archive()["cases"].items():
        assert [(r["plant_g"],r["error_g"]) for r in rows]==[(225,-1),(225,1),(275,-1),(275,1)]
        for r in rows:
            exact=controls[wall][str(r["plant_g"])]
            assert r["controller_g"]==r["plant_g"]+r["error_g"]
            assert r["exact_release_tick"]==exact["hold"]["first_end_ticks"]["combined"]
            for k in ("initial_state","frozen_integral_rad_s2","last_hold_applied_nm"):
                assert r["motion"][k]==exact["motion"][k]
            hold=r["hold"]
            assert model.known.hold.hold.combined.windows(hold["poses"],hold["commands"],.001)==hold["first_end_ticks"]
            if not hold["release_eligible"]:
                assert hold["release_state"] is None and len(hold["commands"])==72


def test_supplied_mass_in_first_motion_command():
    access=model.known.hold.hold.access
    controller=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],(50,70,2.5))
    delta=access.loaded.model.yaw_delta(controller.link("base_column"),2700.)
    start,_,_=model.known.hold.leg.protocol()
    for rows in archive()["cases"].values():
        for r in rows:
            motion=r["motion"]
            q,v=[np.asarray(motion["initial_state"][k]) for k in ("q_rad","v_rad_s")]
            a=36*(start-q)-12*v+motion["frozen_integral_rad_s2"]
            expected=access.loaded.payload.torque(controller,q,v,a,None,delta=delta,payload_kg=r["controller_g"]/1000)
            np.testing.assert_allclose(motion["first_motion_applied_nm"],np.clip(expected,-10.,10.),rtol=0,atol=1e-13)
