import json
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_integral_matrix as model


def test_stock_zero_first_command_and_balanced_matrix():
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-integral-matrix-v1.json"
    doc=json.loads(p.read_text())
    out=model.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    reset=fb.dynamics.load(*model.SOURCE)["run"]
    new=doc["new_stock_zero_run"]
    assert new["initial_state"]==reset["initial_state"]
    assert new["command_reference_sha256"]==reset["command_reference_sha256"]
    q,v=[np.asarray(new["initial_state"][k]) for k in ("q_rad","v_rad_s")]
    base=access.loaded.model.source.matched.inputs()[-2]
    ctrl=access.tare.beam.section_arm(base,(50,70,2.5))
    delta=access.loaded.model.yaw_delta(ctrl.link("base_column"),2700.)
    first=reset["commands"][0]["demanded_acceleration_rad_s2"]
    expected=access.loaded.payload.torque(ctrl,q,v,np.array(first),None,delta=delta,payload_kg=.275)
    np.testing.assert_allclose(expected,new["commands"][0]["requested_nm"],atol=1e-12)
    assert new["hold"]["carried_integral_rad_s2"]==[0.]*6
    assert new["hold"]["initial_state"]=={k:new["arrival"][k] for k in ("q_rad","v_rad_s")}
    assert doc["matrix"]["stock_zero"]==model.metrics(new["motion"],new["hold"])
    for metric,effect in doc["effects"].items():
        rows=doc["matrix"]
        assert effect["matched_minus_stock_reset_effect"]==pytest.approx(
            rows["matched_zero"][metric]-rows["matched_inherited"][metric]-rows["stock_zero"][metric]+rows["stock_inherited"][metric])
