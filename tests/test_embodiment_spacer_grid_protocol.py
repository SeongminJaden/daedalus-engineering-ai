import json
from itertools import permutations, product
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_spacer_grid_protocol as study


def test_byte_regeneration():
    encoded=json.dumps(study.audit(),sort_keys=True,separators=(",", ":"),allow_nan=False)
    assert (encoded+"\n").encode()==study.ARCHIVE.read_bytes()


def test_predeclared_roster_and_first_eligible():
    data=json.loads(study.ARCHIVE.read_bytes())
    expected=list(permutations([list(p) for p in product((444,453),(174,187),(27,36))],2))
    valid=[]
    for r,pair in zip(data["roster"],expected,strict=True):
        assert r["pair_mm"]==list(pair)
        distance=np.linalg.norm(np.subtract(*pair))
        assert distance==r["distance_mm"]
        checks=[*r["first"].values(),r["second_ideal"]]
        ok=(8<=distance<=20 and len(checks)==3 and all(c["reason"] is None for c in checks))
        assert ok==r["eligible"]
        if ok:
            valid.append(list(pair))
    assert data["task"]["goals_mm"]==(valid[0] if valid else None)
    releases={"3.9":[0.,0.,0.],"4.0":[0.,0.,0.]}
    choice,rows=study.select_pair(releases,lambda goal,tool:dict(reason="excluded"))
    assert choice is None and len(rows)==56
    parent=study.source.radial.previous.pinned(study.ARCHIVE.with_name("embodiment-saddle-clip-transfer-v1.json"),study.SADDLE_SHA)
    assert all(mark not in parent["task"]["goals_mm"] for mark in (valid[0] if valid else []))


def test_observed_starts_and_runtime_exclusions():
    data=json.loads(study.ARCHIVE.read_bytes())
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    for wall,c in data["outcomes"].items():
        arm=study.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        state=c["release"]
        goals=data["task"]["goals_mm"] or []
        for xyz,leg in zip(goals,c["legs"],strict=True):
            assert leg["goal_m"]==[v/1000 for v in xyz]
            if state is None:
                assert leg["status"]=="blocked" and leg["run"] is leg["policy"] is None
            else:
                np.testing.assert_array_equal(leg["request"]["tool_xyz"],forward_kinematics(arm,state["q_rad"]).tool_position())
                if leg["reason"]:
                    assert leg["status"]=="excluded" and leg["policy"] is leg["run"] is None
                if leg["run"]:
                    assert leg["status"]==("passed" if all(leg["gates"].values()) else "failed")
            state=study.control16.terminal(leg,state,16)
        assert c["completed"] == (bool(goals) and state is not None)
