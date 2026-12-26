import math
import pytest


def test_matched_clock_and_blocked_handoffs(monkeypatch):
    from projects.manipulator import embodiment_socket_midpoint_control as study
    def forbidden(*args,**kwargs):
        pytest.fail("Excluded midpoint entered query or execution")
    monkeypatch.setattr(study.socket,"execute",forbidden)
    report=study.audit()
    p=report["protocol"]
    assert p["ticks"]==[32,32] and p["payload_kg"]==.150
    assert report["protocol_sha256"]==study.io.digest(p)
    for b in report["branches"]:
        first,second=b["legs"]
        assert first["goal_m"]==[(t+g)/2 for t,g in zip(first["tool_m"],p["goal_m"])]
        assert first["spacing"]["historical_gap_m"]==math.dist(first["goal_m"],[.435,.228,.042])<.02
        assert first["status"]==first["row"]["assessment"]["request_status"]=="excluded_waypoint"
        assert first["row"]["action"] is None and first["row"]["assessment"]["passed"] is None
        assert second["row"] is None and second["status"]=="blocked_predecessor"
        assert not b["completed"]


def test_wrong_handoff_rejected(monkeypatch):
    from projects.manipulator import embodiment_socket_midpoint_control as study
    original=study.cap.verify_release
    monkeypatch.setattr(study.cap,"verify_release",lambda d:dict(original(d),qd_rad_s=[0.]*6))
    with pytest.raises(ValueError,match="direct control"):
        study.audit()
