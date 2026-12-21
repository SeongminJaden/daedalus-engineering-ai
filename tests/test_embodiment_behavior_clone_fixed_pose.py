import json

import numpy as np
from projects.manipulator import embodiment_behavior_clone_fixed_pose as m


def test_all_knots_use_original_rotations_and_same_stand():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-fixed-pose-v1.json").read_text())
    m.fb.bc.verify(doc)
    assert m.study()==doc
    assert doc["passes"] and [r["seed_knot"] for r in doc["pose_knots"]]==[None,0,1,2]
    assert all(r["position_error_m"]<1e-7 and r["orientation_error_rad"]<1e-7 for r in doc["pose_knots"])
    full,old=doc["full_pose_path"],doc["position_only_path"]
    assert full["sample_count"]==old["sample_count"]==145
    assert 0<full["worst"]["ground"]["margin_m"]<old["worst"]["ground"]["margin_m"]
    assert full["max_unwrapped_step_rad"]<.033
    assert full["max_error_vs_original_unraised_fk_samples"]["rotation_rad"]<1e-5


def test_failed_ik_keeps_last_successful_seed():
    _,_,pair,_,_,arm,_=m.previous.model.source.matched.inputs()
    q=np.asarray(pair["policies"]["learned"]["knots"][0]["q_rad"])
    tcp=m.forward_kinematics(arm,q).tool
    good=(tcp[:3,3]+m.position.SHIFT,tcp[:3,:3])
    trial=m.solve(arm,[good,(np.array([5.,0.,0.]),tcp[:3,:3]),good],q)
    assert [r["reached"] for r in trial]==[True,False,True]
    assert trial[2]["seed_knot"]==0 and trial[1]["position_error_m"]>1.
