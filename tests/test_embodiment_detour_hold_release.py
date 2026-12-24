from copy import deepcopy
import hashlib
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_detour_hold_release as study

ARCHIVE=study.HOLD_PATH.with_name("embodiment-detour-hold-release-v1.json")


def test_fixed_release_negative_controls():
    h=json.loads(study.HOLD_PATH.read_bytes())
    assert all(study.release_checks(h).values())
    for k in (4,7):
        altered=deepcopy(h)
        altered["run"]["trace"]=altered["run"]["trace"][:k+1]
        assert not study.release_checks(altered)["clock"]
    h["stock"][1]["pairs"][0]["status"]="positive_material_overlap"
    h["beam"]["checks"]["stress_pa"]=None
    h["run"]["trace"][-1]["task_error_m"]=.001001
    checks=study.release_checks(h)
    assert not any(checks[k] for k in ("clearance","stress","tracking"))


def test_initial_state_frozen_command_and_second_goal():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="200a134d5fd1d64c3c5a53bf15e236e6c931f3b97ffc2f62c6e827431f6d3a97"
    r=json.loads(raw)
    h=json.loads(study.HOLD_PATH.read_bytes())
    second=json.loads(study.hold.residual.SOURCE_PATH.read_bytes())["rows"][1]
    assert r["reference_knots"]==second["reference_knots"] and r["frozen_command"]==second["frozen_policy_command"]
    assert r["original_first_status"]=="fail" and r["original_second_status"]=="blocked_by_prior_waypoint"
    first,last=r["run"]["trace"][0],r["run"]["trace"][-1]
    assert first["q_rad"]==h["run"]["trace"][-1]["q_rad"] and first["qd_rad_s"]==h["run"]["trace"][-1]["qd_rad_s"]
    assert first["reference_q_rad"]!=first["q_rad"]
    assert len(r["run"]["trace"])==21 and last["command"] is None
    assert r["stock"][0]["pairs"]==h["stock"][-1]["pairs"] and r["stock"][-1]["task_time_s"]==3.375
    replay=study.hold.residual.previous.parent.prior
    stock=replay.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    q,v=map(np.asarray,(first["q_rad"],first["qd_rad_s"]))
    tau=inverse_dynamics(arm,q,v,36*(np.array(first["reference_q_rad"])-q)-12*v,2700.)
    np.testing.assert_allclose(tau,first["command"]["requested_nm"],atol=1e-13)
    e=math.dist(forward_kinematics(arm,last["q_rad"]).tool_position(),r["goal_m"])
    assert e==r["run"]["terminal_task_error_m"]
