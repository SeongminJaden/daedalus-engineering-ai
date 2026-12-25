import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_teacher_hold as study


def test_pinned_movement_and_four_tick_continuation():
    r=json.loads(study.ARCHIVE.read_bytes())
    control=json.loads(study.retime.ARCHIVE.read_bytes())
    previous=control["sites"][0]["run"]
    for name,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    assert previous["trace_sha256"]==r["baseline_20_tick_trace_sha256"]
    assert previous["metrics"]==r["baseline_20_tick_metrics"] and not previous["checks"]["tracking"]
    assert r["first_policy_decision"]["command_m"] is None and r["first_command_source"]=="deterministic_gain_one_teacher"
    trace=r["hold"]["trace"]
    assert [s["tick"] for s in trace]==list(range(5))
    for key in ("q_rad","qd_rad_s","reference_q_rad"):
        assert trace[0][key]==previous["terminal"][key]
    assert all(s["reference_q_rad"]==previous["terminal"]["reference_q_rad"] for s in trace)
    assert trace[-1]["time_s"]==.125 and r["hold"]["deadline_s"]==3.25


def test_observed_settling_and_conditional_second_leg():
    r=json.loads(study.ARCHIVE.read_bytes())
    wall=study.retime.supervisor.shelf.transfer.wall
    arm=wall.section_arm(study.retime.prior.source.bc._changed_forearm_length(study.retime.prior.source.bc.build_arm(),-.02),(40,80,3.5))
    trace=r["hold"]["trace"]
    q,v,ref=(np.array(trace[0][k]) for k in ("q_rad","qd_rad_s","reference_q_rad"))
    torque=study.retime.physics.loaded.payload.torque(arm,q,v,36*(ref-q)-12*v,.125)
    np.testing.assert_allclose(torque,trace[0]["command"]["requested_nm"],rtol=0,atol=1e-12)
    for s in trace:
        tcp=forward_kinematics(arm,s["q_rad"]).tool_position()
        assert s["task_error_m"]==pytest.approx(math.dist(tcp,r["task"]["xyz_m"][1]))
    assert r["released"]==all(r["hold"]["checks"].values())
    second=r["second"]
    assert second["deadline_s"]==3.75
    if r["released"]:
        assert second["request"]["tool_xyz"]==tcp.tolist()
        if second["run"]:
            for k in ("q_rad","qd_rad_s","reference_q_rad"):
                assert second["run"]["start"][k]==trace[-1][k]
    else:
        assert second["request"] is None and second["run"] is None
