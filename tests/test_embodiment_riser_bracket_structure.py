import json
import numpy as np
import pytest

from projects.manipulator import embodiment_riser_bracket_structure as model


def test_tip_wrench_gravity_sign_and_torque_projection_at_motion():
    dyn = model.tracking.adapter.prior
    fb = dyn.gravity.attachment.sampled.feedback
    _, _, arm = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    bracket = fb.runner.fixture.load(dyn.gravity.PARENT,dyn.gravity.PARENT_SHA)["cases"]["nominal"]
    q = np.array([.3,-.4,.8,.15,.2,-.1])
    zero = np.zeros(6)
    f,m,lever,tau = model.tip_wrench(arm,q,zero,zero,bracket)
    fk = model.forward_kinematics(arm,q)
    R = fk.link_transforms["forearm"][:3,:3]
    np.testing.assert_allclose(R@f,[0,-bracket["mass_kg"]*9.80665,0],atol=1e-16)
    arm_to_com = lever + R.T @ fk.tool[:3,:3] @ bracket["center_tool_m"]
    np.testing.assert_allclose(m,np.cross(arm_to_com,f),atol=1e-16)
    assert abs(tau[0]) < 1e-15
    v = np.linspace(-.6,.8,6)
    a = np.linspace(1.,-.3,6)
    _,_,_,moving = model.tip_wrench(arm,q,v,a,bracket)
    np.testing.assert_allclose(moving,dyn.increment(arm,q,v,a,bracket).sum(axis=0),atol=1e-14)


def test_archive_preserves_tracking_and_checks_accommodation():
    fb = model.tracking.adapter.prior.gravity.attachment.sampled.feedback
    root = fb.runner.fixture.ROOT
    row = json.loads((root/"embodiment-riser-bracket-structure-v1.json").read_bytes())
    parent = fb.runner.fixture.load(model.PARENT,row["parent_sha256"])
    assert row["pose_sha256"] == parent["pose_sha256"]
    assert row["rigid_failures"] == parent["rigid_failures"] == ["tracking"]
    assert row["structural_samples"] == 768 and row["max_joint_wrench_residual_nm"] < 1e-11
    p = row["peaks"]["displacement_m"]
    assert p["displacement_m"] == pytest.approx(np.linalg.norm(p["tool_vector_local_m"]))
    assert p["legacy_displacement_same_tick_m"] == pytest.approx(np.linalg.norm(
        np.subtract(p["tool_vector_local_m"],p["direct_tool_displacement_local_m"])), abs=1e-15)
    assert row["displacement_pass"] == (p["displacement_m"]<=row["displacement_limit_m"])
    assert row["support_headroom_nm_rad"] == row["support_nm_rad"]-row["minimum_support_nm_rad"]
