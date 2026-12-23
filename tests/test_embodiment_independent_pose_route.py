import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_independent_pose_route as m


def test_regeneration_carry_and_forward_kinematics():
    report=m.study()
    p=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-pose-route-v1.json"
    assert report==json.loads(p.read_text())
    bc=m.route.design.prior.clone.bc
    for c in report["cases"]:
        assert c["excluded_control"]["status"]=="outside_position_reach_bound"
        arm=bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        for i,r in enumerate(c["rows"]):
            assert r["status"]=="accepted"
            sol=r["solution"]
            if i:
                assert sol["seed_q_rad"]==c["rows"][i-1]["solution"]["q_rad"]
            t=forward_kinematics(arm,sol["q_rad"]).tool
            assert np.linalg.norm(t[:3,3]-r["goal_m"])<=report["position_tolerance_m"]
            assert Rotation.from_matrix(t[:3,:3].T@report["orientation_base"]).magnitude()<=report["orientation_tolerance_rad"]


def test_rejected_middle_pose_blocks_next(monkeypatch):
    original=m.solve_seeded
    def fail(arm,goal,rotation,seed):
        r=original(arm,goal,rotation,seed)
        if goal==m.route.ROUTE[1]:
            r["orientation_error_rad"]=.01
        return r
    monkeypatch.setattr(m,"solve_seeded",fail)
    for c in m.study()["cases"]:
        assert [r["status"] for r in c["rows"]]==["accepted","failed","not_attempted_after_failure"]
        assert c["rows"][-1]["solution"] is None
