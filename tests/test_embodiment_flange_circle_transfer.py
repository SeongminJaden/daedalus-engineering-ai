import math
from unittest.mock import Mock

from projects.manipulator import embodiment_flange_circle_transfer as study


def test_geometry_only_seal_then_one_query_per_own_release(monkeypatch):
    registry=study.relay.socket.previous.registry
    register=study.register
    events=[]
    def log_registry():
        hist,train,query,*rest=registry()
        def wrapped(tool,goal):
            events.append(("query",goal))
            return query(tool,goal)
        return hist,train,wrapped,*rest
    def log_register(*args):
        sealed=register(*args)
        events.append(("seal",sealed["body"]["selected_goal_m"]))
        return sealed
    monkeypatch.setattr(study.relay.socket.previous,"registry",log_registry)
    monkeypatch.setattr(study,"register",log_register)
    movement=Mock(side_effect=AssertionError("Abstention must block physical execution"))
    monkeypatch.setattr(study.relay.cap.loaded,"movement",movement)
    r=study.audit()
    body=r["registration"]["body"]
    g=body["selected_goal_m"]
    assert events==[("seal",g),("query",g),("query",g)]
    assert study.io.digest(body)==r["registration"]["sha256"]
    assert g==body["candidates"][1]["goal_m"] and g==next(c["goal_m"] for c in body["candidates"] if c["eligible"])
    assert sum(c["eligible"] for c in body["candidates"])==5
    assert body["center_mm"]==(430,158,79) and body["radius_mm"]==42
    for c,angle in zip(body["candidates"],range(0,360,30),strict=True):
        x,y,z=c["goal_m"]
        assert x==.430 and math.isclose(y,.158+.042*math.cos(math.radians(angle)),abs_tol=1e-12)
        assert math.isclose(z,.079+.042*math.sin(math.radians(angle)),abs_tol=1e-12)
    movement.assert_not_called()
    assert (r["denominator"],r["issued"],r["executed"],r["passes"])==(2,0,0,0)
    for row,ref in zip(r["rows"],(study.grid.lower.YAW,study.grid.YAW),strict=True):
        source=study.io.pinned(ref)
        assert row["start"]==dict(identity=source["identity"],release_sha256=study.io.digest(study.relay.cap.verify_release(source)))
        assert row["status"]=="abstained" and row["action"]["command_m"] is None
        assert row["ik"] is None and row["run"] is None and row["assessment"]["passed"] is None


def test_previous_fixture_is_excluded_in_new_bank():
    report=study.audit()
    old=study.io.pinned(study.BOBBIN)["registration"]["body"]
    body=report["registration"]["body"]
    assert old["history_sha256"]!=body["history_sha256"]
    assert old["training_exclusion_sha256"]==body["training_exclusion_sha256"]
    selected=next(c for c in body["candidates"] if c["eligible"])
    for point in old["candidates"]:
        assert math.dist(selected["goal_m"],point["goal_m"])>=selected["spacing"]["historical_gap_m"]
    assert selected["spacing"]["historical_gap_m"]>=.020
    assert selected["spacing"]["train_gap_m"]>.050
    assert all(check["eligible"] and check["training_delta_gap_m"]>=.004 for check in selected["checks"])
