import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_two_gain as model


def test_compare_matched_arrivals_and_command():
    root=Path(__file__).resolve().parents[1]/"docs/physical_ai"
    study=json.loads((root/"embodiment-behavior-clone-detour-two-gain-v1.json").read_text())
    inputs=model.fb.dynamics.load(*model.SOURCE)["cases"]
    access=model.rate.fit.access
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],(50,70,2.5))
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
    _,target,_=model.rate.fit.known.hold.leg.protocol()
    for name,rows in study["cases"].items():
        for key,row in rows.items():
            base=inputs[name][key]
            assert row["outbound_sha256"]==model.fb.bc._digest(base["motion"])
            hold=row["hold"]
            assert hold["initial_state"]==base["hold"]["initial_state"]
            assert hold["carried_integral_rad_s2"]==base["hold"]["carried_integral_rad_s2"]
            assert row["baseline"]==model.rate.two.metrics(base)
            assert row["revised"]==model.rate.two.metrics(dict(base,hold=hold))
            assert hold["first_end_ticks"]==model.rate.fit.known.hold.hold.combined.windows(hold["poses"],hold["commands"],.001)
            q,v=[np.array(hold["initial_state"][k]) for k in ("q_rad","v_rad_s")]
            c=hold["commands"][0]
            tau=access.loaded.payload.torque(arm,q,v,39.6*(target-q)-13.2*v+c["integral_rad_s2"],
                None,delta=delta,payload_kg=base["fit"]["estimate_kg"])
            np.testing.assert_allclose(c["applied_nm"],np.clip(tau,-10,10),rtol=0,atol=1e-13)


def test_invalid_gain_rejected():
    with pytest.raises(ValueError):
        model.rate.fit.known.hold.run(2,proportional=float("nan"))
