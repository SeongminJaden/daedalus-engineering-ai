import json
from copy import deepcopy
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shim_carrier_transfer as study


def archived():
    return json.loads(study.ARCHIVE.read_bytes())


def test_protocol_and_registered_release():
    report=archived()
    parent=study.source.radial.previous.pinned(study.geometry.ARCHIVE,study.GEOMETRY_SHA)
    receipt=report["receipt"]
    body=receipt["body"]
    assert study.source.digest(body)==receipt["sha256"]
    assert body["goals_mm"]==study.authored_goals()==[[458,188,32],[446,188,38]]
    assert min(report["minimum_historical_goal_distances_m"])>1e-12
    assert report["release"]==parent["release"]
    assert body["release_sha256"]==study.source.digest(report["release"])
    assert body["policy_sha256"]==parent["policy_sha256"]
    assert body["design_sha256"]==parent["properties"]["design_sha256"]
    damaged=deepcopy(parent)
    damaged["decision"]["body"]["choice"]="4.0"
    with pytest.raises(ValueError):
        study.verify_choice(damaged)


def test_feedback_and_censored_outcomes():
    report=archived()
    bc=study.source.radial.bc
    arm=study.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,4.1))
    state=report["release"]
    assert report["required_marks"]==len(report["legs"])==2
    assert report["passed_marks"]==sum(l["status"]=="passed" for l in report["legs"])
    for xyz,leg in zip(study.authored_goals(),report["legs"],strict=True):
        assert leg["goal_m"]==[v/1000 for v in xyz] and leg["start"]==state
        if state is None:
            assert leg["status"]=="blocked" and leg["run"] is leg["policy"] is None
        else:
            np.testing.assert_array_equal(leg["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
        if leg["run"]:
            assert leg["reason"] is None and min(min(g.values()) for g in leg["training_separation"].values())>=.004
            assert leg["status"]==("passed" if all(leg["gates"].values()) else "failed")
        state=study.control16.terminal(leg,state,16)


def test_byte_regeneration():
    generated=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert generated.encode()==study.ARCHIVE.read_bytes()
