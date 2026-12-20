import json
import numpy as np
import pytest

from projects.manipulator import embodiment_riser_bracket_gravity as model


def test_signed_static_increment_and_linearity():
    fb = model.attachment.sampled.feedback
    _, _, arm = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    center = [.011, .018, 0]
    q = np.zeros(6)
    hold, gradient = model.torques(arm, q, center, .02)
    fk = model.forward_kinematics(arm, q)
    point = fk.tool[:3, 3] + fk.tool[:3, :3] @ center
    hand = [np.dot(fk.joint_axes[j.name], np.cross(point - fk.joint_origins[j.name], [0, .02*9.80665, 0]))
            for j in arm.actuated_joints()]
    np.testing.assert_allclose(hold, hand, atol=1e-15)
    np.testing.assert_allclose(hold, gradient, atol=1e-10)
    doubled, _ = model.torques(arm, q, center, .04)
    np.testing.assert_allclose(doubled, 2*hold, atol=1e-15)
    assert np.max(np.abs(hold)) > .001
    assert arm.actuated_joints()[0].name == "j1_base_yaw"
    assert hold[0] == gradient[0] == 0


def test_frozen_sources_and_peak_witnesses():
    fb = model.attachment.sampled.feedback
    fixture = fb.runner.fixture
    row = json.loads((fixture.ROOT/"embodiment-riser-bracket-gravity-v1.json").read_bytes())
    hist = fixture.load(model.attachment.PARENT, model.attachment.PARENT_SHA)
    assert row["extended_pose_history_sha256"] == hist["extended_pose_history_sha256"]
    assert row["original_pose_history_sha256"] == hist["original_pose_history_sha256"]
    assert row["gravity_world_m_s2"] == [0., -9.80665, 0.]
    assert row["source_inertia_gravity_m_s2"] == 9.81
    yaw = row["peak_by_joint"]["j1_base_yaw"]
    assert yaw["min_nm"] == yaw["max_nm"] == 0.
    assert row["pose_count"] == hist["interval_count"]+1
    material = fixture.load(model.PARENT, model.PARENT_SHA)
    assert row["bracket_mass_kg"] == material["cases"]["nominal"]["mass_kg"]
    _, _, base = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    source = fixture.load(fb.PARENT, fb.PARENT_SHA)
    arm = fb.loads.prior.ep.peak.beam.section_arm(base, source["section_mm"])
    assert set(row["peak_by_joint"]) == {j.name for j in arm.actuated_joints()}
    for index, joint in enumerate(arm.actuated_joints()):
        witness = row["peak_by_joint"][joint.name]
        hold, gradient = model.torques(arm, witness["q_rad"], row["center_tool_m"],
                                       row["bracket_mass_kg"])
        assert abs(witness["signed_peak_nm"]) == max(abs(witness["min_nm"]), abs(witness["max_nm"]))
        assert hold[index] == pytest.approx(witness["signed_peak_nm"], abs=1e-14)
        assert abs(hold[index]-gradient[index]) <= row["max_gradient_difference_nm"]+1e-14
