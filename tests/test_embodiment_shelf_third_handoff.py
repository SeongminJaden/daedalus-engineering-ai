import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_third_handoff as study


def test_registry_and_release():
    raw=study.SOURCE.read_bytes()
    p=json.loads(raw)
    r=json.loads(study.ARCHIVE.read_bytes())
    assert hashlib.sha256(raw).hexdigest()==r["source_sha256"]
    assert study.ready(p) and not study.ready(dict(p,sequence_pass=False))
    assert not study.ready(dict(p,checks=dict(p["checks"],tracking=False)))
    task,=[s for s in json.loads(study.second.handoff.first.TASK_FILE.read_bytes())["records"]
           if s["record_id"]==r["source_record_id"]]
    assert r["goals_m"]==task["target_base_m"] and r["split"]==task["split"]=="held_out"
    assert r["absolute_deadlines_s"]==[3.,7.5,10.5] and r["periods"]==[36,60]
    assert r["direct_branch"]==dict(status="blocked_by_first_site",third_run=None)
    assert not r["original_second_control_pass"]


def test_handoff_and_first_command():
    r=json.loads(study.ARCHIVE.read_bytes())
    p=json.loads(study.SOURCE.read_bytes())
    first=study.second.handoff.first
    short=first.timing.prior.via.direct.postures.sites.short
    arm,*_=short.sources()
    if r["third"] is None:
        assert r["ik"]["position_status"]!="reached" and not r["sequence_pass"]
        return
    t=r["third"]
    state=t["start"]
    assert all(state[k]==p["final"][k] for k in ("q_rad","qd_rad_s","reference_q_rad"))
    q,v,ref=map(np.array,(state["q_rad"],state["qd_rad_s"],state["reference_q_rad"]))
    assert max(abs(v))>.001
    np.testing.assert_allclose(short.loaded.payload.torque(arm,q,v,36*(ref-q)-12*v,.125),
                               state["command"]["requested_nm"],atol=1e-10)
    expected=ref+.375*(np.array(r["knots"][2])-ref)
    expected[4]-=1.
    np.testing.assert_allclose(expected,r["knots"][1],atol=1e-15)
    err=math.dist(forward_kinematics(arm,t["final"]["q_rad"]).tool_position(),r["goals_m"][2])
    assert err==pytest.approx(t["metrics"]["error_m"],abs=1e-14)
    pairs=short.schedule.stock_evaluator(arm)(t["stock"]["state"])["pairs"]
    assert min(x["distance_mm"] for x in pairs)==t["stock"]["min_gap_mm"]
    assert r["sequence_pass"]==all(x is True for x in t["checks"].values())
