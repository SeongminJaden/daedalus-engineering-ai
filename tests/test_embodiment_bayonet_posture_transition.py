import json
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_posture_transition as study


def test_exact_dynamic_archive(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Transition invoked IK or contact simulation")
    monkeypatch.setattr(study.choice.governor, "simulate", forbidden)
    monkeypatch.setattr(study.source.radial.bc, "solve_position", forbidden)
    assert (json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_initial_state_schedule_and_applied_torques():
    d=json.loads(study.ARCHIVE.read_bytes())
    witness=study.source.radial.previous.pinned(study.choice.parent.ARCHIVE,study.choice.governor.SHA)
    start=witness["cases"][d["identity"]["drive"]]["contact"]["start_state"]
    trace=d["movement"]["run"]["trace"]
    assert study.choice.parent.prefix.state(trace[0])==start
    assert trace[0]["qd_rad_s"]!=[0.]*6
    for r in trace:
        u=r["tick"]/64
        weight=u**3*(10-15*u+6*u*u)
        expected=np.array(start["reference_q_rad"])*(1-weight)+np.array(d["target_q_rad"])*weight
        assert r["reference_q_rad"]==pytest.approx(expected,abs=1e-13)
        if r["command"]:
            c=r["command"]
            assert c["applied_nm"]==pytest.approx(np.clip(c["requested_nm"],-3.5,3.5))


def test_independent_plane_screen_and_release_gate():
    d=json.loads(study.ARCHIVE.read_bytes())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,3.5))
    movement=d["movement"]
    depths=[float(forward_kinematics(arm,r["q_rad"]).tool_position()[1]-.183) for r in movement["run"]["trace"]]
    assert depths==pytest.approx(movement["fixture"]["depth_m"])
    assert movement["fixture"]["clear"]==(max(depths)<=0)
    permitted=movement["fixture"]["clear"] and all(movement["run"]["checks"][k] for k in commission.MOTION_GATES)
    assert (d["hold"] is not None)==permitted
    if not permitted:
        assert d["handoff"] is d["contact_tracking"] is None


def test_hold_releases_actual_state_and_retains_static_thrust():
    d=json.loads(study.ARCHIVE.read_bytes())
    move,hold=d["movement"]["run"],d["hold"]["run"]
    state=study.choice.parent.prefix.state
    assert state(move["trace"][-1])==state(hold["trace"][0])
    assert all(hold["checks"].values()) and d["hold"]["fixture"]["clear"]
    assert d["handoff"]["state"]==state(hold["trace"][-1])
    assert d["handoff"]["interval"]["bounds_n"][1] >= .75
    assert d["handoff"]["state"]["q_rad"]!=d["target_q_rad"]
    assert d["contact_tracking"] is None
