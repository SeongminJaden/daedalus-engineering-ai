import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_sequential_detour_replay as study

ARCHIVE=study.SOURCE_PATH.with_name("embodiment-sequential-detour-replay-v1.json")


def test_frozen_inputs_and_clock():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="fb2953c855c85fe2882637a4c6ca2f8d18fe1ce1e48f2362659e731759b38814"
    r=json.loads(raw)
    opt=json.loads(study.SOURCE_PATH.read_bytes())
    geometry=opt["checks"]["optimizer"]
    knots=[opt["states"][geometry["keys"][geometry["grid"].index(i)]]["q_rad"] for i in (0,3,8,16,32)]
    first,second=r["rows"]
    assert first["reference_knots"]==knots[:4] and second["reference_knots"]==knots[3:]
    assert first["periods"]==[4,6,10] and second["periods"]==[20]
    assert [first["deadline_s"],second["deadline_s"]]==[.625,1.25]
    trace=first["run"]["trace"]
    for i,t in enumerate((0,4,10,20)):
        np.testing.assert_allclose(trace[t]["reference_q_rad"],knots[i],atol=1e-14)
    if first["status"]!="pass":
        assert second["status"]=="blocked_by_prior_waypoint" and second["run"] is None


def test_command_plant_and_achieved_pose_witness():
    r=json.loads(ARCHIVE.read_bytes())
    first=r["rows"][0]
    trace=first["run"]["trace"]
    arm=study.ticks.parent.stock._changed_forearm_length(study.ticks.parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    q,v=map(np.asarray,(trace[1]["q_rad"],trace[1]["qd_rad_s"]))
    a,b=map(np.array,first["reference_knots"][:2])
    ref,speed,acc=study.SCHEDULE.parent.beam.tracking.prior.state(a,b,1/4,4/32)
    tau=inverse_dynamics(arm,q,v,acc+36*(ref-q)+12*(speed-v),2700.)
    np.testing.assert_allclose(trace[1]["command"]["applied_nm"],np.clip(tau,-4,4),atol=1e-12)
    for _ in range(8):
        q,v=study.SCHEDULE.servo.midpoint_step(arm,q,v,np.clip(tau,-4,4),1/256)
    np.testing.assert_allclose(q,trace[2]["q_rad"],atol=1e-12)
    expected=math.dist(forward_kinematics(arm,trace[-1]["q_rad"]).tool_position(),first["goal_m"])
    assert expected==pytest.approx(first["run"]["terminal_task_error_m"])
    for tick,row in enumerate(trace):
        witness=r["achieved_stock"][tick]
        assert witness["state_id"]==study.ticks.parent.digest([r["identities"]["plant"],row["q_rad"]])
        assert len(witness["pairs"])==10
