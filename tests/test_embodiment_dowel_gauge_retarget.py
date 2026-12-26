import math

import numpy as np
import pytest
from core.assembly import forward_kinematics, joint_torques
from core.assembly import gravity_vector


@pytest.fixture(scope="module")
def report():
    from projects.manipulator import embodiment_dowel_gauge_retarget as study
    return study.audit()


def test_fixed_goals_and_paired_copy(report):
    assert report["goals_m"] == [[.456, .184, .037], [.445, .196, .045]]
    assert min(r["training_m"] for r in report["spacing"]) >= .004
    short, nominal = report["cases"]
    assert math.isclose(nominal["forearm_length_m"] - short["forearm_length_m"], .02)
    for donor, candidate in zip(short["rows"], nominal["rows"], strict=True):
        assert donor["goal_m"] == candidate["goal_m"]
        assert candidate["copied_short"]["q_rad"] == donor["retargeted"]["q_rad"]
        assert candidate["copied_short"]["error_m"] > .019
        assert candidate["retargeted"]["error_m"] <= report["task"]["ik_tolerance_m"]
        assert {k for k, v in candidate["retargeted"]["checks"].items() if not v} == {"mass"}
        assert len(candidate["retargeted"]["stock_pairs"]) == 10
    assert report["eligible_retargeted_lengths"] == ["short"]


def test_static_holding_against_fk_virtual_work(report):
    from projects.manipulator import embodiment_dowel_gauge_retarget as study
    bc, geometry = study.sim.source.radial.bc, study.sim.source.transfer.wall
    arm = geometry.section_arm(bc.build_arm(), (40, 80, 3.56))
    row = report["cases"][1]["rows"][0]["retargeted"]
    q = np.asarray(row["q_rad"])
    def tcp(joints):
        return forward_kinematics(arm, joints).tool_position()
    h = 1e-5
    jac = np.column_stack([(tcp(q + h*e) - tcp(q - h*e))/(2*h) for e in np.eye(6)])
    torque = joint_torques(arm, q, 2700.) - jac.T @ (report["payload_kg"]*gravity_vector())
    np.testing.assert_allclose(torque, row["load"]["holding_nm"], rtol=0, atol=1e-8)
    assert math.isclose(math.dist(row["tcp_m"], report["goals_m"][0]), row["error_m"])
