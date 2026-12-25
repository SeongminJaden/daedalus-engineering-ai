import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_timed_connection as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_reset_clock_and_torque():
    d=read()
    r=d["run"]
    trace=r["trace"]
    assert d["achieved_handoff"] is None and trace[0]["qd_rad_s"]==[0.]*6
    assert trace[0]["q_rad"]==trace[0]["reference_q_rad"]==d["prescribed_reset"]["q_rad"]
    assert [s["time_s"] for s in trace]==[i/32 for i in range(9)]
    assert d["source_subgoal_time_s"]==pytest.approx(.7/3)
    assert sum(any(abs(v)>4. for v in s["command"]["requested_nm"]) for s in trace if s["command"])==r["metrics"]["clips"]==4
    assert max(abs(v) for s in trace if s["command"] for v in s["command"]["applied_nm"])==4.
    assert r["checks"]["stock"] and not r["checks"]["stress_pa"] and not r["checks"]["tracking"]
    assert all(s["status"]=="blocked_failed_first_leg" for s in d["successors"])


def test_reference_vs_achieved_endpoint():
    d=read()
    p=study.paths.radial.previous.pinned(study.paths.ARCHIVE,study.PARENT)
    arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    goal=p["decision"]["command_m"]
    err=lambda q: math.dist(forward_kinematics(arm,q).tool_position(),goal)
    assert err(d["samples"][-1]["q_rad"])==pytest.approx(.000082456091959)
    assert err(d["run"]["trace"][-1]["q_rad"])==pytest.approx(d["run"]["metrics"]["error_m"])
    assert d["run"]["metrics"]["error_m"]>.023 and d["run"]["checks"]["displacement_m"]
