import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_heldout_manipulability as study


def test_ellipsoid_matches_centered_fk_and_gram_eigenproblem():
    report = study.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-heldout-manipulability-v1.json"
    frozen = json.loads(path.read_bytes())
    src = study.prior.source
    bc = src.retarget.bc
    poses = {c["design_sha256"]:c for c in src.retarget.frozen.load(*src.SOURCE)["cases"]}
    assert len(report["records"]) == 24 and sum(r["accepted"] for r in report["records"]) == 14
    for r, archive in zip(report["records"], frozen["records"], strict=True):
        assert r["parent_row_sha256"] == archive["parent_row_sha256"]
        e = r["ellipsoid"]
        if e is None:
            assert r["accepted"] is False and archive["ellipsoid"] is None
            continue
        c = poses[r["design_sha256"]]
        arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        q = np.array(c["policies"][r["policy"]]["samples"][r["sample"]]["ik"]["retarget_q_rad"])
        h = 1e-5
        J = np.array([(forward_kinematics(arm,q+h*d).tool_position()-forward_kinematics(arm,q-h*d).tool_position())
                      /(2*h) for d in np.eye(len(q))]).T
        vals, dirs = np.linalg.eigh(J@J.T)
        np.testing.assert_allclose(np.sqrt(vals[::-1]), e["singular_values_m_per_rad"], rtol=1e-9)
        assert abs(dirs[:,0] @ e["weakest_axis_base"]) > 1-1e-10
        assert e["rank"] == 3 and e["worst_direction_rad_per_m"] >= e["chord_rad_per_m"]
        np.testing.assert_allclose(e["singular_values_m_per_rad"],archive["ellipsoid"]["singular_values_m_per_rad"])


def test_degenerate_and_rank_deficient_axes():
    assert study.ellipsoid(np.eye(3))["weakest_axis_base"] is None
    e = study.ellipsoid(np.diag([2.,1.,0.]))
    assert e["rank"] == 2 and e["worst_direction_rad_per_m"] is None
    np.testing.assert_allclose(e["weakest_axis_base"],[0,0,1])
