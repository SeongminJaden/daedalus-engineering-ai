import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_detour_site_fold_retime as study


def test_frozen_controls_and_time_scaling():
    raw=study.SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==study.SHA
    source,r=json.loads(raw),json.loads(study.ARCHIVE.read_bytes())
    old,=[s for s in source["runs"] if s["name"]=="wrist_fold_one"]
    assert r["control"]["metrics"]==old["metrics"] and r["knots"]==old["knots"]
    assert all(r[k]==source[k] for k in ("target_id","payload_kg","design_sha256","goal_m","limits","kp","kd","plant_hz","controller_hz"))
    trace=r["run"]["trace"]
    for k in ("q_rad","qd_rad_s"):
        assert trace[0][k]==old["run"]["trace"][0][k]
    for i in range(0,min(len(trace),97),3):
        assert trace[i]["reference_q_rad"]==old["run"]["trace"][i*2//3]["reference_q_rad"]
    assert r["deadline_s"]==3. and r["periods"]==[36,60]


def test_old_deadline_and_effort_and_beam_witness():
    r=json.loads(study.ARCHIVE.read_bytes())
    short=study.prior.via.direct.postures.sites.short
    arm,*_=short.sources()
    trace=r["run"]["trace"]
    err=math.dist(forward_kinematics(arm,trace[64]["q_rad"]).tool_position(),r["goal_m"])
    assert err==pytest.approx(r["original_deadline_error_m"],abs=1e-14)
    cmds=[s["command"] for s in trace if s["command"]]
    effort=sum(x*x/32 for c in cmds for x in c["applied_nm"])
    assert effort==pytest.approx(r["effort"]["total_squared_applied_nm2_s"],abs=1e-11)
    assert sum(bool(c["clipped_joints"]) for c in cmds)==r["effort"]["clipped_commands"]
    w=r["beam"]["peaks"]["stress_pa"]
    q,v=map(np.asarray,(trace[w["tick"]]["q_rad"],trace[w["tick"]]["qd_rad_s"]))
    tau=np.asarray(trace[w["tick"]-int(w["side"]=="left")]["command"]["applied_nm"])
    a=short.loaded.solve(arm,q,v,tau,2700.)
    beam=short.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    demand=beam.response(arm,beam.section(arm),(q,v,a),.125,tau,elbow)
    assert demand["peak_stress_pa"]==pytest.approx(w["stress_pa"],abs=1e-8)
    assert all(len(t["pairs"])==10 for t in r["stock"])
    assert r["passes"]==all(v is True for v in r["checks"].values())
