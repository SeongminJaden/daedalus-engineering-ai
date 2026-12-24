import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_second_retime as study


def test_preserved_handoff_and_revised_clock():
    raw=study.SOURCE.read_bytes()
    r=json.loads(study.ARCHIVE.read_bytes())
    src=json.loads(raw)
    assert hashlib.sha256(raw).hexdigest()==study.SHA==r["control_sha256"]
    direct,fold=src["rows"]
    assert direct["status"]==r["direct_branch"]["status"]=="blocked_by_first_site"
    assert r["direct_branch"]["second_run"] is None and r["control"]["metrics"]==fold["metrics"]
    assert r["knots"]==fold["knots"] and r["first_metrics"]==fold["first_metrics"]
    assert r["start"]["q_rad"]==fold["handoff_q_rad"] and r["start"]["qd_rad_s"]==fold["handoff_qd_rad_s"]
    assert r["start"]["reference_q_rad"]==fold["handoff_reference_rad"]
    assert r["absolute_deadlines_s"]==[3,7.5] and r["control"]["absolute_deadlines_s"]==[3,6]
    assert r["periods"]==[54,90] and r["control"]["periods"]==[36,60]
    assert r["at_old_deadline"]["time_s"]==3 and r["final"]["time_s"]==4.5
    assert r["at_old_deadline"]["reference_q_rad"]==fold["run"]["trace"][64]["reference_q_rad"]


def test_effort_fk_and_physically_matched_witness():
    r=json.loads(study.ARCHIVE.read_bytes())
    short=study.handoff.first.timing.prior.via.direct.postures.sites.short
    arm,*_=short.sources()
    for state in (r["at_old_deadline"],r["final"]):
        error=math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),r["goals_m"][1])
        assert error==pytest.approx(state["task_error_m"],abs=1e-14)
    witness=r["stress_witness"]
    q,v=map(np.array,(witness["state"]["q_rad"],witness["state"]["qd_rad_s"]))
    tau=np.array(witness["applied_nm"])
    acc=short.loaded.solve(arm,q,v,tau,2700.)
    beam=short.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    value=beam.response(arm,beam.section(arm),(q,v,acc),.125,tau,elbow)["peak_stress_pa"]
    assert value==pytest.approx(r["metrics"]["peaks"]["stress_pa"]["stress_pa"],abs=1e-8)
    eff=r["effort"]
    assert sum(x*x for x in eff["per_joint_rms_applied_nm"])*4.5==pytest.approx(eff["total_squared_applied_nm2_s"])
    assert r["stock"]["count"]==10*r["sample_count"] and r["sequence_pass"]==all(r["checks"].values())
