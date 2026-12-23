import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_clone_nullspace_rotation as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-clone-nullspace-rotation-v1.json"


def test_archive_and_independent_fk_checks():
    record = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(record,indent=2,allow_nan=False)+"\n").encode()
    assert len(record["pairs"]) == 4
    for pair in record["pairs"]:
        arm = study.prior.clone.bc._changed_forearm_length(study.prior.clone.bc.build_arm(),pair["forearm_change_m"])
        assert len(pair["sites"]) == 3
        for r in pair["sites"]:
            assert r["status"] == "applied"
            p, s = r["primary"], r["secondary"]
            assert s["actual_rotation_rad"] < p["actual_rotation_rad"]
            assert arm.within_limits(s["q_rad"], tol=0)
            assert s["total_joint_step_rad"] <= .2
            assert np.linalg.norm(r["linear_translation_change_m"]) < 1e-14
            assert r["command_residual_change_m"] > 0
            original = study.prior.load(*study.SOURCE)
            op = next(row for row in original["pairs"] if row["pair_id"] == pair["pair_id"])
            q0 = op["steps"][r["site"]-1]["increment"]["q_before_rad"]
            f0 = forward_kinematics(arm,q0).tool
            f1 = forward_kinematics(arm,s["q_rad"]).tool
            np.testing.assert_allclose(np.cos(s["actual_rotation_rad"]), (np.trace(f1[:3,:3].T@f0[:3,:3])-1)/2, atol=1e-14, rtol=0)
            np.testing.assert_allclose(s["cartesian_command_residual_m"], np.linalg.norm(f1[:3,3]-f0[:3,3]-r["action_m"]))


def test_rank_and_exhausted_step_budget():
    assert study.null_direction(np.zeros((6,6)),np.ones(6))[2] is None
    assert study.null_direction(np.eye(6)[:,:3],np.ones(3))[2] is None
    source = study.prior.load(*study.SOURCE)["pairs"][0]
    original = source["steps"][0]["increment"]
    arm = study.prior.clone.bc._changed_forearm_length(study.prior.clone.bc.build_arm(),source["forearm_change_m"])
    cap = np.linalg.norm(np.subtract(original["q_after_rad"],original["q_before_rad"]))
    result = study.compare(arm,original,cap)
    assert result["status"] == "abstained_no_feasible_improvement"
    assert result["primary"] == result["secondary"]
