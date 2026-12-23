import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_demo_ik_tracking as track


def test_archive_reproduces_and_preserves_modes():
    data=track.study()
    path=track.schedule.DATA/"embodiment-demo-ik-tracking-v1.json"
    assert path.read_bytes()==(json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert {(c["change_m"],c["mode"]) for c in data["cases"]}=={
        (v,m) for v in (-.02,0.,.02) for m in ("independent","carried")}
    for case in data["cases"]:
        assert len(case["segments"])==3
        for seg in case["segments"]:
            assert len(seg["errors_m"])==101 and seg["over_threshold_count"]==0
            assert seg["peak"]["grid_index"] in (0,100)
            assert seg["peak"]["error_m"]==max(seg["errors_m"])


def test_midpoint_uses_joint_and_cartesian_arithmetic_means():
    parent=json.loads((track.schedule.DATA/track.PARENT).read_text())
    case=parent["cases"][3]
    a,b=case["rows"][1:3]
    arm=track.schedule.demo.build_arm()
    seg=track.segment(arm,a,b,.005)
    q=[(x+y)/2 for x,y in zip(a["q_rad"],b["q_rad"])]
    goal=[(x+y)/2 for x,y in zip(a["target_m"],b["target_m"])]
    assert seg["errors_m"][50]==pytest.approx(math.dist(forward_kinematics(arm,q).tool_position(),goal))
    assert seg["times_s"]==[.35,.8]
    assert seg["errors_m"][0]==pytest.approx(a["residual_m"])


def test_failed_or_inconsistent_knot():
    parent=json.loads((track.schedule.DATA/track.PARENT).read_text())
    a,b=parent["cases"][2]["rows"][:2]
    arm=track.schedule.demo.build_arm()
    blocked=track.segment(arm,a,dict(b,status="unresolved",q_rad=None),.005)
    assert blocked["peak"] is None and not blocked["assessed"]
    assert blocked["knot_statuses"]==["reached","unresolved"]
    with pytest.raises(ValueError,match="FK residual"):
        track.segment(arm,a,dict(b,residual_m=1.),.005)
