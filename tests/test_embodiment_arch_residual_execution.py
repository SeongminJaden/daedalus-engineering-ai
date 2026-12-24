import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_residual_execution as study


def test_matched_initialization_and_abstention_guard(monkeypatch):
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    b,a=r["branches"]["baseline"],r["branches"]["adapted"]
    assert b[0]["request"]["tool_xyz"]==a[0]["request"]["tool_xyz"]
    assert b[0]["request"]["goal_xyz"]==a[0]["request"]["goal_xyz"]
    assert [s["status"] for s in b]==["abstained","blocked_by_predecessor","blocked_by_predecessor"]
    assert all(s["run"] is None for s in b) and all(s["request"] is None for s in b[1:])
    arm=study.source.bc._changed_forearm_length(study.source.bc.build_arm(),-.02)
    def forbidden(*args):
        pytest.fail("No IK, plant or stock execution on abstention")
    monkeypatch.setattr(study.source.bc,"solve_position",forbidden)
    monkeypatch.setattr(study.physics.loaded,"phase",forbidden)
    again=study.branch(arm,{},"baseline",r["task"]["xyz_m"],r["initialization"]["ik"]["retarget_q_rad"],forbidden)
    assert again==b


def test_independent_fk_command_and_physical_witnesses():
    r=json.loads(study.ARCHIVE.read_bytes())
    arm=study.source.bc._changed_forearm_length(study.source.bc.build_arm(),-.02)
    q=r["initialization"]["ik"]["retarget_q_rad"]
    model=json.loads(study.source.ARCHIVE.read_bytes())["model"]
    active=True
    for row in r["branches"]["adapted"]:
        if not active:
            assert row["request"] is row["decision"] is row["run"] is None
            continue
        req=row["request"]
        tool=forward_kinematics(arm,q).tool_position()
        np.testing.assert_array_equal(tool,req["tool_xyz"])
        active=row["status"]=="passed"
        if row["run"]:
            t=row["run"]
            cmd=np.array(req["tool_xyz"])+np.subtract(req["goal_xyz"],req["tool_xyz"])@np.array(model["weights"])
            np.testing.assert_array_equal(cmd,row["decision"]["command_m"])
            assert q==t["start"]["q_rad"]
            q=t["final"]["q_rad"]
            assert math.dist(forward_kinematics(arm,q).tool_position(),row["goal_m"])==pytest.approx(t["metrics"]["error_m"])
            assert t["checks"]["sampled_stock_clear"]==(not t["failed_pairs"] and t["pair_count"]==170)
            assert active==all(v is True for v in t["checks"].values())
    actual=study.physics.schedule.stock_evaluator(arm)(dict(q_rad=r["initialization"]["ik"]["retarget_q_rad"],tick=0))
    assert actual==r["initialization"]["stock"]
