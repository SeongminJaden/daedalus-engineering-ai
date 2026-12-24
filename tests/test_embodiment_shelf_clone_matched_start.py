import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_clone_matched_start as study


def test_pinned_sources_and_position_match():
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    arm=study.sequence.loaded.assembly()
    short,*_=study.sequence.sites.short.sources()
    seed=r["common_seed_rad"]
    target=forward_kinematics(short,seed).tool_position()
    init=r["initialization"]
    q=init["ik"]["retarget_q_rad"]
    assert init["matched"] and arm.within_limits(q,tol=0.)
    assert 0<math.dist(q,seed)==pytest.approx(init["joint_delta_norm_rad"])
    assert math.dist(forward_kinematics(arm,seed).tool_position(),target)==pytest.approx(.02)
    assert math.dist(forward_kinematics(arm,q).tool_position(),target)==pytest.approx(init["residual_m"])
    assert init["residual_m"]<=.0001
    assert r["original_nominal"]["rows"][0]["status"]=="abstained"


def test_gate_and_actual_nominal_outcomes():
    r=json.loads(study.ARCHIVE.read_bytes())
    arm=study.sequence.loaded.assembly()
    policy=json.loads(study.first.source.ARCHIVE.read_bytes())
    before=r["initialization"]["ik"]["retarget_q_rad"]
    allowed=True
    for i,row in enumerate(r["rows"]):
        if not allowed:
            assert row["status"]=="blocked_by_predecessor" and row["request"] is row["run"] is None
            continue
        request=row["request"]
        np.testing.assert_array_equal(request["tool_xyz"],forward_kinematics(arm,before).tool_position())
        assert row["decision"]==study.first.source.prior.issue(policy["model"],request["tool_xyz"],r["goals_m"][i])
        sim=row["run"]
        if sim and "final" in sim and sim["final"]:
            assert sim["start"]["q_rad"]==before
            tcp=forward_kinematics(arm,sim["final"]["q_rad"]).tool_position()
            assert math.dist(tcp,row["goal_m"])==pytest.approx(sim["achieved_to_goal_m"])
            assert math.dist(tcp,row["decision"]["command_target_xyz_m"])==pytest.approx(sim["achieved_to_command_m"])
            assert sim["passes"]==all(v is True for v in sim["checks"].values())
            before=sim["final"]["q_rad"]
        allowed=row["status"]=="passed"
    assert r["sequence_pass"]==all(row["status"]=="passed" for row in r["rows"])


def test_initialization_failure_blocks_all_inference(monkeypatch):
    seed=json.loads(study.previous.ARCHIVE.read_bytes())["common_seed_rad"]
    monkeypatch.setattr(study.sequence.sites.ik,"solve_position",lambda *args:dict(
        position_status="unresolved",retarget_q_rad=seed,within_joint_limits=True))
    def forbidden(*args):
        pytest.fail("uninitialized state queried or simulated")
    monkeypatch.setattr(study.first.source.prior,"issue",forbidden)
    monkeypatch.setattr(study.first,"execute",forbidden)
    r=study.audit()
    assert [row["status"] for row in r["rows"]]==["initialization_failed","blocked_by_predecessor","blocked_by_predecessor"]
    assert not r["sequence_pass"]
