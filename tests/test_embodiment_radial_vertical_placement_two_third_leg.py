import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_placement_two_third_leg as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_preserved_achieved_handoff_and_goal():
    d=read()
    src=study.paths.radial.previous.pinned(study.second.ARCHIVE,study.PARENT)
    end=src["result"]["run"]["trace"][-1]
    assert d["handoff"]=={k:end[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    assert max(map(abs,d["handoff"]["qd_rad_s"]))>0 and d["handoff"]["q_rad"]!=d["handoff"]["reference_q_rad"]
    assert d["second_trace_sha256"]==src["result"]["run"]["trace_sha256"]
    assert (d["start_tick"],d["deadline_tick"],d["deadline_s"],len(d["successors"]))==(80,120,3.75,3)
    assert d["request"]["goal_xyz"]==pytest.approx([.45,.21,.05])
    arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    assert forward_kinematics(arm,end["q_rad"]).tool_position().tolist()==d["request"]["tool_xyz"]
    assert math.dist(d["request"]["tool_xyz"],d["request"]["goal_xyz"])==pytest.approx(d["decision"]["radius_m"])


def test_outcome_and_unexecuted_suffix():
    d=read()
    r=d["result"]
    if r["run"] is not None:
        passing=[s for s in r["seeds"] if s["passes"] and s["path"]["summary"]["sampled_pass"]]
        assert r["selected"]==min(passing,key=lambda s:(s["from_start_norm_rad"],s["name"]))["name"]
        trace=r["run"]["trace"]
        assert all(trace[0][k]==v for k,v in d["handoff"].items())
        assert trace[-1]["task_error_m"]==r["run"]["metrics"]["error_m"]
        assert (r["status"]=="passed")==all(r["run"]["checks"].values())
    assert d["waypoint_passed"]==(r["status"]=="passed")
    assert d["source_reference_s"]==.7
    assert all(s["status"]==("unassessed_outside_scope" if r["status"]=="passed" else "blocked_by_predecessor") for s in d["successors"])


def test_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
