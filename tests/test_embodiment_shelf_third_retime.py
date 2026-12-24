import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_third_retime as study


def test_original_branch_and_both_clocks():
    raw=study.SOURCE.read_bytes()
    p=json.loads(raw)
    r=json.loads(study.ARCHIVE.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==r["control_sha256"]
    assert r["control"]["metrics"]==p["third"]["metrics"] and r["knots"]==p["knots"]
    assert r["prior_checkpoint_errors_m"]==p["prior_checkpoint_errors_m"]
    assert r["direct_branch"]["status"]=="blocked_by_first_site" and r["direct_branch"]["third_run"] is None
    assert r["absolute_deadlines_s"]==[3,7.5,12] and r["control"]["absolute_deadlines_s"]==[3,7.5,10.5]
    assert r["periods"]==[54,90] and p["periods"]==[36,60]
    assert all(r["start"][k]==p["third"]["start"][k] for k in ("q_rad","qd_rad_s","reference_q_rad"))
    assert r["at_old_deadline"]["time_s"]==3 and r["final"]["time_s"]==4.5
    assert r["control"]["sequence_pass"] is False


def test_achieved_tracking_effort_and_load():
    r=json.loads(study.ARCHIVE.read_bytes())
    short=study.third.second.handoff.first.timing.prior.via.direct.postures.sites.short
    arm,*_=short.sources()
    for state in (r["at_old_deadline"],r["final"]):
        assert math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),r["goals_m"][2])==pytest.approx(state["task_error_m"],abs=1e-14)
    witness=r["stress_witness"]
    q,v=map(np.array,(witness["state"]["q_rad"],witness["state"]["qd_rad_s"]))
    tau=np.array(witness["applied_nm"])
    a=short.loaded.solve(arm,q,v,tau,2700.)
    beam=short.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    assert beam.response(arm,beam.section(arm),(q,v,a),.125,tau,elbow)["peak_stress_pa"]==pytest.approx(
        r["metrics"]["peaks"]["stress_pa"]["stress_pa"],abs=1e-8)
    assert 4.5*sum(x*x for x in r["effort"]["per_joint_rms_applied_nm"])==pytest.approx(r["effort"]["total_squared_applied_nm2_s"])
    pairs=short.schedule.stock_evaluator(arm)(r["stock"]["state"])["pairs"]
    assert min(p["distance_mm"] for p in pairs)==r["stock"]["min_gap_mm"]
    assert r["sequence_pass"]==all(x is True for x in r["checks"].values())
