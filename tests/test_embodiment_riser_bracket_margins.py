import json

import numpy as np
import pytest

from projects.manipulator import embodiment_riser_bracket_margins as model


def test_compare_at_same_tick_retaining_sign_and_unassessed_rating():
    x = np.array([[3., 2., -2.], [1., -5., -2.], [4., 0., -1.]])
    row = model.summarize(x, 5.5)
    assert row["baseline_peak"]["tick"] == 0 and row["augmented_peak"]["tick"] == 1
    assert row["maximum_paired_margin_loss_nm"] == 2
    assert row["augmented_peak"]["augmented_margin_nm"] == -.5
    assert row["status"] == "fail"
    for rating in (None, np.nan):
        rec = model.summarize(x, rating)
        assert rec["status"] == "unassessed" and rec["maximum_paired_margin_loss_nm"] is None


def test_archive_pose_identities_and_component_witnesses():
    fb = model.prior.attachment.sampled.feedback
    fixture = fb.runner.fixture
    row = json.loads((fixture.ROOT / "embodiment-riser-bracket-margins-v1.json").read_bytes())
    source = fixture.load(model.PARENT, model.PARENT_SHA)
    assert row["pose_count"] == 769
    for key in ("original_pose_history_sha256", "extended_pose_history_sha256"):
        assert row[key] == source[key]
    assert row["gravity_world_m_s2"] == [0, -9.80665, 0]
    loads = fixture.load(fb.PARENT, row["registered_loads_sha256"])
    assert row["payload_mass_kg"] == loads["physical_payload_kg"]
    assert row["payload_center_tool_m"] == loads["payload_com_tool_m"]
    for name, axis in row["by_joint"].items():
        assert axis["output_limit_nm"] == 10.
        for key in ("baseline_peak", "augmented_peak", "maximum_paired_loss_witness"):
            v = axis[key]
            assert v["baseline_nm"] == pytest.approx(v["links_nm"]+v["payload_nm"])
            assert v["augmented_nm"] == pytest.approx(v["baseline_nm"]+v["bracket_nm"])
            assert v["augmented_margin_nm"] == pytest.approx(10.-abs(v["augmented_nm"]))
        inc = source["peak_by_joint"][name]
        assert axis["maximum_paired_margin_loss_nm"] <= abs(inc["signed_peak_nm"])+1e-13
    assert row["by_joint"]["j1_base_yaw"]["augmented_peak"]["augmented_margin_nm"] == 10.


def test_total_weight_moment_against_direct_sum_on_shoulder():
    fb = model.prior.attachment.sampled.feedback
    _, _, base = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    loads = fb.runner.fixture.load(fb.PARENT, fb.PARENT_SHA)
    arm = fb.loads.prior.ep.peak.beam.section_arm(base, loads["section_mm"])
    q = [.3, .6, -.9, .15, .7, -.2]
    pose = model.forward_kinematics(arm, q)
    payload = (loads["physical_payload_kg"], loads["payload_com_tool_m"])
    bracket = (.0016632, [.011, .018, 0.])
    parts = model.components(arm, q, payload, bracket)
    joints = arm.ordered_joints()
    joint = joints[1]
    masses_positions = []
    for j in joints[1:]:
        link = arm.link(j.child)
        T = pose.link_transforms[j.child]
        masses_positions.append((link.mass_kg(model.DENSITY), T[:3, 3]+T[:3, :3]@link.com_local()))
    for mass, local in (payload, bracket):
        masses_positions.append((mass, pose.tool[:3, 3]+pose.tool[:3, :3]@local))
    expected = sum(pose.joint_axes[joint.name] @ np.cross(pos-pose.joint_origins[joint.name], [0, mass*9.80665, 0])
                   for mass, pos in masses_positions)
    assert sum(p[1] for p in parts) == pytest.approx(expected)
