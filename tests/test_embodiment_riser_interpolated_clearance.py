import json
import math
import numpy as np

from projects.manipulator import embodiment_riser_interpolated_clearance as model


def test_nearer_endpoint_chord_and_common_proximal_rotation():
    radii=[(1,"elbow",.2)]
    lower,loss=model.bound(.02,.03,np.array([2.,.2]),radii)
    assert loss==.4*math.sin(.05)
    assert lower<=.02-loss
    assert model.bound(.02,.03,[2.,0.],radii)==(.02,0.)


def test_archived_worst_segments_dense_replay_and_terminal_coverage():
    fb=model.sampled.feedback
    root=fb.runner.fixture.ROOT
    result=json.loads((root/"embodiment-riser-interpolated-clearance-v1.json").read_bytes())
    prior=fb.runner.fixture.load(model.PARENT,model.PARENT_SHA)
    assert result["original_pose_history_sha256"]==prior["pose_history_sha256"]
    assert result["interval_count"]==768 and result["final_time_s"]==4.
    assert result["interval_pair_checks"]==7680 and len(result["pair_minima"])==10
    assert result["all_interpolated_pairs_separated"] and result["full_feedback_replay_equal"]
    _,_,arm=next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    for row in result["pair_minima"]:
        assert row["end_tick"]==row["start_tick"]+1
        assert row["signed_lower_m"]<=min(row["endpoint_lower_m"])-row["relative_motion_allowance_m"]
        for fraction in np.linspace(0.,1.,17):
            q=np.array(row["start_q_rad"])+fraction*np.subtract(row["end_q_rad"],row["start_q_rad"])
            pose=model.sampled.forward_kinematics(arm,q)
            a,b=[model.sampled.box(pose.link_transforms[n],prior["link_size_local_xyz_m"][n]) for n in row["pair"]]
            assert model.sampled.box_projection_margin(*a,*b)["projection_margin_m"]>=row["signed_lower_m"]
