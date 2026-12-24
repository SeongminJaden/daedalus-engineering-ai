import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_nominal_authored as study


def test_matched_commands_clocks_and_single_executed_leg():
    r=json.loads(study.ARCHIVE.read_bytes())
    for name,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    src=json.loads(study.matched.ARCHIVE.read_bytes())
    f=src["rows"][0]
    trial=r["rows"][0]
    a=trial["run"]
    assert r["protocol"]["ik_seed_q_rad"]==f["planner_seed_rad"]
    assert a["start"]["q_rad"]==f["run"]["start"]["q_rad"]
    assert a["start"]["qd_rad_s"]==f["run"]["start"]["qd_rad_s"]
    assert a["final"]["tick"]==f["run"]["final"]["tick"]==96
    assert a["trace_sha256"]!=f["run"]["trace_sha256"]
    assert trial["paired"]["clone_trace_sha256"]==f["run"]["trace_sha256"]
    assert r["command_source"]=="authored Cartesian goal"
    assert r["protocol"]["goal_m"]!=r["clone_command_m"]
    assert r["deadlines_s"]==src["deadlines_s"]
    for k,d in trial["paired"]["authored_minus_clone"].items():
        assert d==trial["paired"]["authored"][k]-trial["paired"]["clone"][k]
    assert all(row["run"] is row["paired"] is None and row["status"]=="blocked_by_predecessor" for row in r["rows"][1:])
    assert not r["route_eligible"]


def test_independent_fk_and_invalid_start_stock():
    r=json.loads(study.ARCHIVE.read_bytes())
    seq=study.matched.sequence
    arm=seq.loaded.assembly()
    a=r["rows"][0]["run"]
    q0,via,end=map(np.array,a["knots"])
    expected=q0+.375*(end-q0)
    expected[4]-=1.
    np.testing.assert_allclose(via,expected,rtol=0,atol=1e-14)
    assert math.dist(forward_kinematics(arm,end).tool_position(),r["protocol"]["goal_m"])==pytest.approx(a["ik"]["retarget_error_m"])
    assert math.dist(forward_kinematics(arm,a["final"]["q_rad"]).tool_position(),r["protocol"]["goal_m"])==pytest.approx(a["metrics"]["error_m"])
    pairs=seq.sites.short.schedule.stock_evaluator(arm)(dict(tick=0,q_rad=q0.tolist()))["pairs"]
    assert r["initialization"]["failed_pairs"]==[p for p in pairs if p["status"]!="positive_gap"]
    assert r["initialization"]["failed_pairs"] and not r["initialization"]["valid_stock"]


def test_wrong_initial_velocity_refused_before_replay(monkeypatch):
    original=study.comparison.pin
    def altered(path,sha):
        record=original(path,sha)
        if path==study.matched.ARCHIVE:
            record["common_start_velocity_rad_s"][0]+=1e-3
        return record
    monkeypatch.setattr(study.comparison,"pin",altered)
    monkeypatch.setattr(study.matched.first,"execute",lambda *a:pytest.fail("Unpaired run started"))
    with pytest.raises(ValueError,match="Incompatible"):
        study.audit()
