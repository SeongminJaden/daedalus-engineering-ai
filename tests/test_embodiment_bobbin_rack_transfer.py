import math
from unittest.mock import Mock
from projects.manipulator import embodiment_bobbin_rack_transfer as study


def test_registration_exclusions_and_no_policy_or_dynamics(monkeypatch):
    query=Mock(side_effect=AssertionError("excluded query evaluated"))
    registry=study.relay.socket.previous.registry
    def guarded():
        hist,train,_,*rest=registry()
        return hist,train,query,*rest
    monkeypatch.setattr(study.relay.socket.previous,"registry",guarded)
    report=study.audit()
    query.assert_not_called()
    sealed=report["registration"]
    body=sealed["body"]
    threshold=study.relay.cap.parent.gate.prior.rack.TASK["min_historical_goal_m"]
    assert study.io.digest(body)==sealed["sha256"]
    assert body["selected_goal_m"] is None
    assert tuple(tuple(v) for v in body["marks_mm"])==((431,152,77),(441,152,77),(451,152,77))
    for c,xyz in zip(body["candidates"],study.MARKS_MM,strict=True):
        assert c["goal_m"]==[v/1000 for v in xyz]
        assert math.dist(c["goal_m"],c["spacing"]["nearest_historical_m"])==c["spacing"]["historical_gap_m"]<threshold
        assert not c["eligible"] and all(x["eligible"] for x in c["checks"])
    assert report["passes"]==0 and report["denominator"]==2
    for row in report["rows"]:
        assert row["action"] is None and row["ik"] is None and row["run"] is None
        assert row["assessment"]["passed"] is None and row["assessment"]["metrics"] is None


def test_both_releases_are_own_achieved_yaw_states():
    report=study.audit()
    for ref,start in zip((study.grid.lower.YAW,study.grid.YAW),report["registration"]["body"]["starts"],strict=True):
        source=study.io.pinned(ref)
        assert start["identity"]==source["identity"]
        assert start["release_sha256"]==study.io.digest(study.relay.cap.verify_release(source))
    assert len({r["start"]["release_sha256"] for r in report["rows"]})==2
