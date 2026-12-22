import json
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_behavior_clone_detour_integral_reset as model


def test_archived_control_and_single_change_at_handoff():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-integral-reset-v1.json"
    doc=json.loads(path.read_text())
    leg=model.matched.timing.timing.prior.outbound.leg
    fb=leg.hold.fb
    baseline=fb.dynamics.load(*model.SOURCE)
    run=doc["run"]
    assert run["initial_state"]==baseline["initial_state"]
    start,target,n=leg.protocol()
    kinematics=[list(fb.dynamics.quintic(start,target,i/n,n/48)) for i in range(n+1)]
    raw=[[x.tolist() for x in ref] for ref in kinematics]
    inherited=np.asarray(doc["inherited_integral_rad_s2"])
    biased=[[q.tolist(),v.tolist(),(a+inherited).tolist()] for q,v,a in kinematics]
    assert fb.bc._digest(raw)==doc["raw_reference_kinematics_sha256"]
    zero_bias=[[q.tolist(),v.tolist(),(a+np.zeros_like(a)).tolist()] for q,v,a in kinematics]
    assert fb.bc._digest(zero_bias)==run["command_reference_sha256"]
    assert fb.bc._digest(biased)==baseline["command_reference_sha256"]
    delta=np.subtract(baseline["commands"][0]["demanded_acceleration_rad_s2"],run["commands"][0]["demanded_acceleration_rad_s2"])
    np.testing.assert_allclose(delta,inherited,atol=1e-12)
    h=run["hold"]
    assert h["carried_integral_rad_s2"]==run["frozen_integral_rad_s2"]==[0.]*6
    arrival=np.array(run["arrival"]["q_rad"])
    protocol=fb.dynamics.load(*leg.extension.SOURCE)
    caps=np.array(protocol["caps_rad_s2"])
    caps[4]=5.3
    np.testing.assert_allclose(h["commands"][0]["integral_rad_s2"],np.clip(protocol["ki_s3"]*(target-arrival)/48,-caps,caps))
    assert h["initial_state"]=={k:run["arrival"][k] for k in ("q_rad","v_rad_s")}
    assert leg.hold.combined.windows(h["poses"],h["commands"],protocol["command_residual_limit_nm"])==h["first_end_ticks"]
