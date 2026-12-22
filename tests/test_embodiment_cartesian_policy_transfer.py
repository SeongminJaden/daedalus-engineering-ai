import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_cartesian_policy_transfer as transfer


def test_pairs_replay_and_goal_screen_uses_achieved_fk():
    doc = transfer.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-policy-transfer-v1.json"
    archived = json.loads(path.read_bytes())
    assert doc == archived
    assert len(doc["records"]) == 6
    assert {r["split"] for r in doc["records"]} == {"development","held_out","negative_control"}
    for r,stored in zip(doc["records"],archived["records"],strict=True):
        bc = transfer.learned.bc
        arm = bc._changed_forearm_length(bc.build_arm(),r["forearm_delta_m"])
        assert r["record_id"] == stored["record_id"]
        for p,t in r["policies"].items():
            assert t["passed_sites"] == (1 if r["split"] == "negative_control" else 3)
            for s,expected in zip(t["rows"],stored["policies"][p]["rows"],strict=True):
                xyz = forward_kinematics(arm,s["retained_q_rad"]).tool_position()
                np.testing.assert_allclose(math.dist(xyz,s["goal_m"]),expected["goal_error_m"],atol=1e-12)
                assert s["passes"] == (s["ik"]["success"] and math.dist(xyz,s["goal_m"])<=.001)


def test_remote_failure_retains_state_under_both_policies():
    doc = transfer.study()
    for r in doc["records"]:
        if r["task"] == "remote_shelf":
            for trial in r["policies"].values():
                a,b = trial["rows"]
                assert b["ik"]["position_status"] == "outside_reach_bound"
                assert not b["passes"] and b["retained_q_rad"] == a["retained_q_rad"]
                assert b["achieved_m"] == a["achieved_m"]
