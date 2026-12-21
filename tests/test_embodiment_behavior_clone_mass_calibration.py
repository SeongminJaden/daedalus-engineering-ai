import json
import math

import numpy as np
import pytest
from core.assembly import joint_torques
from projects.manipulator import embodiment_behavior_clone_mass_calibration as m


def test_mass_sensitivity_by_two_independent_arm_statics():
    _,_,pair,_,arm,other,_=m.previous.inputs()
    q=pair["policies"]["teacher"]["knots"][0]["q_rad"]
    background,sensitivity=m.hold_model(arm,q)
    mass0=arm.link("forearm").mass_kg(m.DENSITY)
    mass1=other.link("forearm").mass_kg(m.DENSITY)
    independent=(joint_torques(arm,q,m.DENSITY)-joint_torques(other,q,m.DENSITY))/(mass0-mass1)
    np.testing.assert_allclose(sensitivity,independent,atol=1e-13)
    np.testing.assert_allclose(background+mass1*sensitivity,joint_torques(other,q,m.DENSITY),atol=1e-13)
    assert m.infer(1.,2.,m.SENSITIVITY_FLOOR)["status"]=="unobservable"
    assert m.infer(0.,2.,1.)["status"]=="inconsistent_negative_mass"
    with pytest.raises(ValueError,match="Nonfinite"):
        m.infer(math.nan,2.,1.)


def test_single_fit_replays_distinct_validation_poses():
    r=m.study()
    assert r==json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-mass-calibration-v1.json").read_text())
    assert r["selected_joint"]=="j2_shoulder" and r["absolute_mass_error_kg"]<1e-12
    assert [c["joint"] for c in r["channels"] if c["mass_kg"] is not None]==["j2_shoulder","j3_elbow"]
    poses={p["pose_sha256"] for p in r["validation"]}
    assert len(poses)==r["validation_unique_poses"]==13 and r["fit_pose_sha256"] not in poses
    assert len({site["task_id"] for p in r["validation"] for site in p["origins"]})==2
    assert max(p["max_error_nm"] for p in r["validation"])<1e-12
