import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_third_leg as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_true_handoff_and_registered_goal():
    d=read()
    previous=study.paths.radial.previous.pinned(study.second.ARCHIVE,study.PARENT)
    end=previous["result"]["run"]["trace"][-1]
    assert d["handoff"]=={k:end[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    assert max(map(abs,d["handoff"]["qd_rad_s"]))>0
    assert d["request"]["goal_xyz"]==previous["successors"][0]["goal_m"]==[.47,.22,-.04]
    assert d["second_trace_sha256"]==previous["result"]["run"]["trace_sha256"]
    assert (d["start_tick"],d["deadline_tick"],d["deadline_s"],len(d["successors"]))==(80,120,3.75,3)
    arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    assert forward_kinematics(arm,end["q_rad"]).tool_position().tolist()==d["request"]["tool_xyz"]
    assert math.dist(d["request"]["tool_xyz"],d["request"]["goal_xyz"])==pytest.approx(d["decision"]["radius_m"])


def test_selection_gates_and_abstention():
    d=read()
    r=d["result"]
    assert study.execute(None,None,None,None,{"command_m":None},None,None)==dict(status="abstained",seeds=[],selected=None,run=None)
    if r["run"] is not None:
        passing=[s for s in r["seeds"] if s["passes"] and s["path"]["summary"]["sampled_pass"]]
        assert r["selected"]==min(passing,key=lambda s:(s["from_start_norm_rad"],s["name"]))["name"]
        trace=r["run"]["trace"]
        assert all(trace[0][k]==v for k,v in d["handoff"].items())
        assert r["run"]["trace_sha256"]==study.prior.digest(trace)
        assert (r["status"]=="passed")==all(r["run"]["checks"].values())
    assert all(s["status"]==("unassessed_outside_scope" if r["status"]=="passed" else "blocked_by_predecessor") for s in d["successors"])


def test_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
