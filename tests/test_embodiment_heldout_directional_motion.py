import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics

from projects.manipulator import embodiment_heldout_directional_motion as study


def test_frozen_direction_is_recovered_by_independent_centered_fk():
    report = study.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-heldout-directional-motion-v1.json"
    archive = json.loads(path.read_bytes())
    data = study.source.retarget.frozen.load(*study.source.SOURCE)
    bc = study.source.retarget.bc
    parents = {c["design_sha256"]:c for c in data["cases"]}
    assert len(report["records"]) == 24
    assert sum(r["solution"] is None for r in report["records"]) == 10
    for row, stored in zip(report["records"], archive["records"], strict=True):
        assert row["parent_row_sha256"] == stored["parent_row_sha256"]
        if row["solution"] is None:
            assert row["status"] == stored["status"] == "start_not_accepted"
            continue
        result = row["solution"]
        parent = parents[row["design_sha256"]]
        arm = bc._changed_forearm_length(bc.build_arm(),parent["forearm_change_m"])
        q = np.array(parent["policies"][row["policy"]]["samples"][row["sample"]]["ik"]["retarget_q_rad"])
        dq = np.array(result["joint_rad_per_m"])
        h = 1e-6
        xyz = [forward_kinematics(arm,q + sign*h*dq).tool_position() for sign in (-1,1)]
        np.testing.assert_allclose((xyz[1]-xyz[0])/(2*h),result["direction_base"],atol=1e-8,rtol=0)
        np.testing.assert_allclose(dq, stored["solution"]["joint_rad_per_m"], atol=1e-10,rtol=0)


def test_redundant_joint_minimum_and_unattainable_direction():
    J = np.array([[1.,1.,0.],[0.,0.,1.],[0.,0.,0.]])
    result = study.directional_solution(J,[1,0,0])["solution"]
    np.testing.assert_allclose(result["joint_rad_per_m"],[.5,.5,0])
    assert study.directional_solution(J,[0,0,1])["solution"] is None
    assert study.directional_solution(J,[0,0,0])["status"] == "coincident_goals"
