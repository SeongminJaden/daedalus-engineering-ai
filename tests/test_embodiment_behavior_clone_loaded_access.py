import json
from functools import partial
import numpy as np

from projects.manipulator import embodiment_behavior_clone_loaded_access as m


def test_unloaded_step_equivalence():
    _,_,pair,_,_,arm,_=m.model.source.matched.inputs()
    q=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    v=np.linspace(.01,.03,arm.dof)
    delta=m.model.yaw_delta(arm.link("base_column"),2700.)
    solve=partial(m.payload.acceleration,delta=delta,payload_kg=0.)
    ref=[(q,np.zeros(6),np.zeros(6))]*2
    state,result=m.simulate(arm,(q,v),ref,delta,solve,q)
    expected,_,_,control=m.settle.replay.phase(arm,(q,v),ref,4,delta)
    np.testing.assert_allclose(state,expected,atol=1e-14,rtol=0)
    assert result["requested_headroom_nm"]==control["requested_headroom_nm"]


def test_archive_load_is_plant_only_and_timeout_preserved():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-loaded-access-v1.json").read_text())
    m.fb.bc.verify(d)
    assert d["controller_payload_kg"]==0. and d["plant_payload_kg"]==.25
    assert d["unloaded"]["hold"]["status"]=="confirmed"
    row=d["loaded"]
    approach=row["approach"]
    assert approach["termination"]=="joint_travel"
    assert approach["failure"]["failed_joints"]==["j5_wrist_pitch"]
    assert approach["clipped_updates"]==0 and row["hold"] is None
    assert not approach["clearance"]["observed_sampled_pass"]
    assert any(r["observed"]=="envelope_overlap" for r in approach["clearance"]["failed"])
