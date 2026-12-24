import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_site_fold_shelf_handoff as study


def test_registered_sequence_and_release():
    raw=study.SOURCE.read_bytes()
    r=json.loads(study.ARCHIVE.read_bytes())
    src=json.loads(raw)
    assert hashlib.sha256(raw).hexdigest()==r["source_sha256"]
    task,=[t for t in json.loads(study.first.TASK_FILE.read_bytes())["records"] if t["record_id"]==r["source_record_id"]]
    assert task["target_base_m"][:2]==r["goals_m"] and task["split"]==r["split"]=="held_out"
    assert r["absolute_deadlines_s"]==[3,6]
    blocked,fold=r["rows"]
    assert blocked["status"]=="blocked_by_first_site" and blocked["ik"] is blocked["run"] is blocked["stock"] is None
    before=src["runs"][1]["run"]["trace"][-1]
    after=fold["run"]["trace"][0]
    assert src["runs"][1]["passes"] and fold["first_pass"]
    assert all(before[k]==after[k] for k in ("q_rad","qd_rad_s","reference_q_rad"))
    assert max(map(abs,after["qd_rad_s"]))>.01
    assert fold["stock"][0]["global_time_s"]==3 and fold["stock"][-1]["global_time_s"]==6
    assert len(fold["stock"])==len(fold["run"]["trace"])==97


def test_independent_start_command_and_terminal_witness():
    r=json.loads(study.ARCHIVE.read_bytes())
    fold=r["rows"][1]
    short=study.first.timing.prior.via.direct.postures.sites.short
    arm,*_=short.sources()
    trace=fold["run"]["trace"]
    state=trace[0]
    q,v,ref=map(np.asarray,(state["q_rad"],state["qd_rad_s"],state["reference_q_rad"]))
    tau=short.loaded.payload.torque(arm,q,v,36*(ref-q)-12*v,.125)
    np.testing.assert_allclose(tau,state["command"]["requested_nm"],atol=1e-10)
    goal=r["goals_m"][1]
    assert math.dist(forward_kinematics(arm,trace[-1]["q_rad"]).tool_position(),goal)==pytest.approx(fold["metrics"]["error_m"],abs=1e-14)
    samples=fold["stock"]
    near=min(samples,key=lambda s:s["min_gap_mm"])
    fresh=short.schedule.stock_evaluator(arm)(trace[near["tick"]])["pairs"]
    assert short.loaded.digest(fresh)==near["pairs_sha256"]
    assert fold["passes"]==all(v is True for v in fold["checks"].values())
