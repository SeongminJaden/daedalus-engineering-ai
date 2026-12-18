import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from projects.manipulator import embodiment_terminal_error as terminal


def test_errors_are_signed_in_base_axes():
    target = np.eye(4)
    target[:3,:3] = Rotation.from_euler("z",70,degrees=True).as_matrix()
    actual = target.copy()
    actual[:3,:3] = Rotation.from_rotvec([-.2,0.,0.]).as_matrix() @ target[:3,:3]
    actual[:3,3] += [-.001,.002,-.003]
    err = terminal.signed_pose_error(actual,target)
    assert err["position_base_m"] == pytest.approx([-.001,.002,-.003])
    assert err["rotation_vector_base_rad"] == pytest.approx([-.2,0.,0.],abs=1e-12)
    assert err["position_norm_m"] == pytest.approx(np.sqrt(14)*.001)
    assert err["angle_rad"] == pytest.approx(.2)


def test_terminal_and_transient_are_distinct_and_truncation_retained():
    _,_,arm,design = next(terminal.qualified_designs())
    knots = np.array([r["q_rad"] for r in design["waypoints"]])
    targets = [q for i,j,q,_,_ in terminal.segment_samples(knots,np.linspace(0,2,len(knots)),8)
               if j<8 or i==len(knots)-2]
    rows = [dict(plant_steps=4,q_rad=q.copy()) for q in targets[1:]]
    rows[-1]["q_rad"][0] += .1
    run = dict(status="completed",elapsed_s=2.,clip_steps=[0]*6,control_trace=rows)
    result = terminal.summarize(arm,design,run)
    assert result["preterminal_rms_position_m"] < 1e-14
    assert result["terminal"]["angle_rad"] == pytest.approx(.1)
    assert result["tracking_rms_position_m"] == pytest.approx(result["terminal"]["position_norm_m"]/np.sqrt(97))
    run.update(status="sampled_joint_travel_violation",elapsed_s=95/48,control_trace=rows[:-1])
    assert terminal.summarize(arm,design,run)["terminal"] is None
