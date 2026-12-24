import hashlib
import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_clone_sequence as trial


def test_achieved_handoff_and_registered_clocks():
    r=json.loads(trial.ARCHIVE.read_bytes())
    for file,digest in r["sources"].items():
        assert hashlib.sha256((trial.ARCHIVE.parent/file).read_bytes()).hexdigest()==digest
    original=json.loads(trial.first.ARCHIVE.read_bytes())
    assert r["rows"][0]["run"]["final"]==original["trial"]["final"]
    assert r["absolute_deadlines_s"]==[3,7.5,12]
    arm,*_=trial.sites.short.sources()
    for prev,row in zip(r["rows"],r["rows"][1:]):
        if prev["status"]!="passed":
            assert row["request"] is row["run"] is None
            continue
        before=prev["run"]["final"]
        req=row["request"]
        assert req["tool_xyz"]==forward_kinematics(arm,before["q_rad"]).tool_position().tolist()
        assert req["observed_state_sha256"]==trial.loaded.digest(before)
        if row["run"] and "start" in row["run"]:
            sim=row["run"]
            for k in ("q_rad","qd_rad_s","reference_q_rad"):
                assert sim["start"][k]==before[k]
            if sim["checks"]["completed"]:
                assert sim["final"]["tick"]==144 and sim["stock"]["count"]==1450
            tcp=forward_kinematics(arm,sim["final"]["q_rad"]).tool_position()
            assert math.dist(tcp,req["goal_xyz"])==pytest.approx(sim["achieved_to_goal_m"])
            assert math.dist(tcp,row["decision"]["command_target_xyz_m"])==pytest.approx(sim["achieved_to_command_m"])
    assert r["sequence_pass"]==all(row["status"]=="passed" for row in r["rows"])


def test_failed_and_abstained_predecessor_blocks_queries(monkeypatch):
    def forbidden(*args):
        pytest.fail("Blocked branch was executed")
    monkeypatch.setattr(trial,"continuation",forbidden)
    monkeypatch.setattr(trial.first.source.prior,"issue",forbidden)
    goals=[[0.,0.,0.]]*3
    rows=trial.advance(None,{},goals,{"passes":False},{})
    assert all(r["status"]=="blocked_by_predecessor" and r["request"] is None for r in rows)
    arm,*_=trial.sites.short.sources()
    original=json.loads(trial.first.ARCHIVE.read_bytes())
    calls=[]
    def abstain(model,tool,goal):
        calls.append(goal)
        return dict(status="abstained_outside_hull",command_target_xyz_m=None)
    monkeypatch.setattr(trial.first.source.prior,"issue",abstain)
    rows=trial.advance(arm,{},goals,original["trial"],{})
    assert calls==goals[1:2]
    assert [r["status"] for r in rows]==["abstained","blocked_by_predecessor"]
    assert all(r["run"] is None for r in rows)


def test_every_issued_command_matches_pinned_frozen_model():
    import numpy as np
    from scipy.spatial import ConvexHull
    r=json.loads(trial.ARCHIVE.read_bytes())
    model=json.loads(trial.first.source.ARCHIVE.read_bytes())["model"]
    assert trial.first.source.digest(model)==r["policy_sha256"]
    planes=ConvexHull(model["support"]).equations
    for row in r["rows"]:
        if row["request"] is None:
            assert row["decision"] is None
            continue
        p=row["request"]
        d=np.subtract(p["goal_xyz"],p["tool_xyz"])
        distance=max(planes[:,:3]@d+planes[:,3])
        gate=row["decision"]
        assert distance==pytest.approx(gate["max_signed_facet_distance_m"],abs=1e-14)
        if distance<=gate["tolerance_m"]:
            expected=p["tool_xyz"]+d@np.array(model["weights"])
            np.testing.assert_allclose(gate["command_target_xyz_m"],expected,rtol=0,atol=1e-15)
        else:
            assert gate["command_target_xyz_m"] is None
