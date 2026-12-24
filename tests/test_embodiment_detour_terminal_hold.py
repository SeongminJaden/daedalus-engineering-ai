import hashlib
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_detour_terminal_hold as study

ARCHIVE=study.residual.SOURCE_PATH.with_name("embodiment-detour-terminal-hold-v1.json")


def test_exact_state_carry_and_fixed_clock():
    raw=ARCHIVE.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="aefbd8916a780a57040ff9b613322ae708d4685b07ce62c6939d1eb6acb233e6"
    r=json.loads(raw)
    old=json.loads(study.residual.SOURCE_PATH.read_bytes())
    end=old["rows"][0]["run"]["trace"][-1]
    trace=r["run"]["trace"]
    assert [row["time_s"] for row in trace]==[i/32 for i in range(9)]
    assert trace[0]["q_rad"]==end["q_rad"] and trace[0]["qd_rad_s"]==end["qd_rad_s"]
    assert np.linalg.norm(trace[0]["qd_rad_s"])>0
    assert all(s["reference_q_rad"]==end["reference_q_rad"] for s in trace)
    assert [s["command"] is not None for s in trace]==[True]*8+[False]
    assert r["entry_deadline_status"]=="fail" and r["second_leg_status"]=="blocked_by_prior_waypoint"
    assert r["stock"][0]["pairs"]==old["achieved_stock"][-1]["pairs"]


def test_tracking_command_and_final_stock_independently():
    r=json.loads(ARCHIVE.read_bytes())
    replay=study.residual.previous.parent.prior
    stock=replay.ticks.parent.stock
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    observed=[]
    for i,s in enumerate(r["run"]["trace"]):
        q,v=map(np.array,(s["q_rad"],s["qd_rad_s"]))
        error=math.dist(forward_kinematics(arm,q).tool_position(),r["goal_m"])
        if error<=.001:
            observed.append(i)
        if s["command"] is not None:
            desired=36*(np.array(r["reference_q_rad"])-q)-12*v
            np.testing.assert_allclose(inverse_dynamics(arm,q,v,desired,2700.),s["command"]["requested_nm"],atol=1e-13)
    assert r["within_goal_hold_ticks"]==observed
    pairs=stock.geometry.contacts(arm,q,stock.geometry.cad.require_kernel())
    assert [p for p in pairs if not p["adjacent"]]==r["stock"][-1]["pairs"]
