import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_second_leg as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_frozen_handoff():
    d=read()
    p=study.paths.radial.previous.pinned(study.extended.ARCHIVE,study.PARENT)
    saved=p["new_cases"][1]["run"]["trace"][-1]
    assert d["handoff"]=={k:saved[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    assert max(map(abs,d["handoff"]["qd_rad_s"]))>0
    assert d["handoff"]["q_rad"]!=d["handoff"]["reference_q_rad"]
    arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,3.5))
    assert forward_kinematics(arm,saved["q_rad"]).tool_position().tolist()==d["request"]["tool_xyz"]
    assert d["decision"]["radius_m"]==pytest.approx(math.dist(d["request"]["tool_xyz"],d["request"]["goal_xyz"]))
    assert d["deadline_s"]==2.5 and len(d["successors"])==4


def test_deterministic_selection_and_result():
    d=read()
    r=d["result"]
    if d["decision"]["command_m"] is None:
        assert r["status"]=="abstained" and not r["seeds"] and r["run"] is None
    else:
        feasible=[s for s in r["seeds"] if s["passes"] and s["path"]["summary"]["sampled_pass"]]
        expected=min(feasible,key=lambda s:(s["from_start_norm_rad"],s["name"]),default=None)
        assert r["selected"]==(expected["name"] if expected else None)
        if expected is not None:
            trace=r["run"]["trace"]
            assert all(trace[0][k]==v for k,v in d["handoff"].items())
            assert trace[-1]["time_s"]==1.25
            assert r["run"]["trace_sha256"]==study.prior.digest(trace)
            assert (r["status"]=="passed")==all(r["run"]["checks"].values())
        else:
            assert r["run"] is None


def test_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
