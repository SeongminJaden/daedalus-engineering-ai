import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_wall_prefix as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_fixed_start_and_donor_seed_lineage():
    d=read()
    pin=study.paths.radial.previous.pinned
    baseline=pin(study.second.first.ARCHIVE,study.second.PARENT)
    third=study.wall.source.previous.source
    older=[baseline,pin(study.second.ARCHIVE,third.PARENT),pin(third.ARCHIVE,study.wall.source.previous.PARENT)]
    assert all(s["result"]["selected"]=="carried_q" for s in older)
    assert d["prescribed_start"]==baseline["prescribed_start"]
    assert d["initial_tcp_m"]==baseline["request"]["tool_xyz"]
    assert d["properties"]["design_sha256"]!=d["baseline_design_sha256"]
    assert [r["ticks"] for r in d["rows"]]==[40,40,48]
    assert len(d["static_preparation"]["samples"])==17 and d["achieved_commissioning"] is None


def test_actual_candidate_requests_and_stops():
    d=read()
    arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,4))
    state=d["prescribed_start"]
    active=d["static_preparation"]["summary"]["sampled_pass"] and d["initial_error_m"]<=.0001
    for r in d["rows"]:
        if not active:
            assert r["status"]=="blocked" and r["run"] is None and r["request"] is None
            continue
        assert r["request"]["tool_xyz"]==forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        active=r["status"]=="passed"
        if r["run"] is not None:
            run=r["run"]
            assert all(run["trace"][0][k]==v for k,v in state.items())
            state={k:run["trace"][-1][k] for k in state}
            assert run["metrics"]["error_m"]==pytest.approx(math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),r["goal_m"]))
            assert active==all(run["checks"].values())
    assert len(d["successors"])==3 and d["prefix_passed"]==active


def test_byte_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
