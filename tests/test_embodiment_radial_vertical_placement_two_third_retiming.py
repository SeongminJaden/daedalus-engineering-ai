import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_placement_two_third_retiming as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_parent_control_and_fixed_ik():
    d=read()
    src=study.source.paths.radial.previous.pinned(study.source.ARCHIVE,study.PARENT)
    assert d["baseline"]["metrics"]==src["result"]["run"]["metrics"]
    assert d["baseline"]["checks"]==src["result"]["run"]["checks"]
    assert d["request"]==src["request"] and d["decision"]==src["decision"]
    s=next(v for v in src["result"]["seeds"] if v["name"]==src["result"]["selected"])
    assert d["end_q_rad"]==s["ik"]["retarget_q_rad"] and d["ik_sha256"]==study.timing.digest(s["ik"])
    assert all(d["run"]["trace"][0][k]==v for k,v in src["handoff"].items())


def test_clock_and_achieved_errors():
    d=read()
    p=study.source.paths
    arm=p.transfer.wall.section_arm(p.radial.bc._changed_forearm_length(p.radial.bc.build_arm(),-.02),(40,80,3.5))
    trace=d["run"]["trace"]
    for i,err in [(40,d["error_at_3_75s_m"]),(48,d["run"]["metrics"]["error_m"])]:
        assert math.dist(forward_kinematics(arm,trace[i]["q_rad"]).tool_position(),d["request"]["goal_xyz"])==pytest.approx(err)
        assert trace[i]["time_s"]==i/32
    assert (d["start_tick"],d["deadline_tick"],d["deadline_s"])==(80,128,4.)
    assert d["waypoint_passed"]==all(d["run"]["checks"].values())
    assert len(d["successors"])==3
    assert all(s["status"]==("unassessed_outside_scope" if d["waypoint_passed"] else "blocked_by_predecessor") for s in d["successors"])


def test_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
