import hashlib
import json
import math

import numpy as np
import pytest

from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_wall_after_hold as study


def test_reproducible_archive():
    text = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert study.ARCHIVE.read_bytes() == (text + "\n").encode()


def test_exact_handoffs_roster_and_policy_requests():
    report = json.loads(study.ARCHIVE.read_bytes())
    raw = study.hold.ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == report["sources"][study.hold.ARCHIVE.name]
    prior = json.loads(raw)
    roster = json.loads(study.prefix.ARCHIVE.read_bytes())
    assert [r["goal_m"] for r in report["rows"]] == [s["goal_m"] for s in roster["successors"][1:]]
    model = json.loads(study.paths.radial.ARCHIVE.read_bytes())["model"]
    paths = study.paths
    arm = paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(), -.02),
                                          (40, 80, 4))
    state = prior["trace"][-1]
    for row in report["rows"]:
        if state is None:
            assert row["status"] == "blocked" and all(row[k] is None for k in ("request","decision","ik","path","run"))
            continue
        assert row["handoff"] == {k:state[k] for k in study.STATE}
        tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
        assert row["request"]["tool_xyz"] == tool
        assert row["decision"] == paths.radial.predict(model, tool, row["goal_m"])
        if row["ik"]:
            assert row["ik"]["name"] == "carried_q" and row["ik"]["seed_rad"] == state["q_rad"]
        if row["run"]:
            samples = row["path"]["samples"]
            endpoint = row["ik"]["ik"]["retarget_q_rad"]
            np.testing.assert_allclose([s["q_rad"] for s in samples], np.linspace(state["q_rad"], endpoint, 17), atol=1e-14)
            assert all(s["pair_count"] == 10 and all(s["checks"].values()) for s in samples)
            trace = row["run"]["trace"]
            assert all(trace[0][k] == state[k] for k in study.STATE)
            xyz = forward_kinematics(arm, trace[-1]["q_rad"]).tool_position()
            assert trace[-1]["task_error_m"] == pytest.approx(math.dist(xyz,row["goal_m"]), abs=1e-13)
        state = row["run"]["trace"][-1] if row["status"] == "passed" else None


def test_stop_before_second_request_on_failure(monkeypatch):
    seen = []
    def failed(*args):
        seen.append(args[4])
        return dict(status="static_endpoint_failed", handoff=args[3], request=None, decision=None, ik=None, path=None, run=None)
    monkeypatch.setattr(study, "attempt", failed)
    result = study.audit()
    assert len(seen) == 1
    assert [row["status"] for row in result["rows"]] == ["static_endpoint_failed", "blocked"]
    assert not result["final_waypoint_passed"]
