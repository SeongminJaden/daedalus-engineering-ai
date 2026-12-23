import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics, geometric_jacobian
from projects.manipulator import embodiment_pose_action_step as m


def test_paired_step_matches_augmented_least_squares_and_pose_residuals():
    report = m.study()
    cmd = report["command"]
    for c in report["cases"]:
        arm = m._changed_forearm_length(m.build_arm(), c["forearm_change_m"])
        q = np.array(m.SEED)
        weight = np.diag([1]*3 + [.1]*3)
        system = np.vstack([weight @ geometric_jacobian(arm, q), .01*np.eye(6)])
        rhs = np.r_[weight @ np.r_[cmd["translation_m"], cmd["rotation_vector_rad"]], np.zeros(6)]
        np.testing.assert_allclose(c["dq_rad"], np.linalg.lstsq(system, rhs, rcond=None)[0], atol=1e-13)
        initial, final = (forward_kinematics(arm, v).tool for v in (q, c["q_after_rad"]))
        delta = Rotation.from_matrix(final[:3,:3] @ initial[:3,:3].T)
        remaining = Rotation.from_rotvec(c["rotation_residual_base_rad"])
        np.testing.assert_allclose((remaining * delta).as_rotvec(), cmd["rotation_vector_rad"], atol=1e-12)
        np.testing.assert_allclose(final[:3,3]-initial[:3,3]+c["translation_residual_base_m"], cmd["translation_m"])


def test_singular_pose_cap_and_invalid_controls():
    arm = m.build_arm()
    cmd = m.study()["command"]
    cmd["step_cap_rad"] = .0001
    r = m.step(arm, np.zeros(6), **cmd)
    assert r["rank"] < 6 and r["scaled_condition"] is None and r["norm_capped"]
    assert np.linalg.norm(r["dq_rad"]) == pytest.approx(.0001)
    for key, value in (("frame","tool"), ("characteristic_length_m",0), ("rotation_vector_rad",[4,0,0])):
        with pytest.raises(ValueError):
            m.step(arm, m.SEED, **{**cmd, key:value})
