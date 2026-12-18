import numpy as np
import pytest
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_fixture_ik as fixture


def test_frozen_cartesian_targets_reached_and_limits_screened():
    result = fixture.study()
    arms = {role:arm for role,_,arm in fixture.frozen_arms()}
    assert [t["task_id"] for t in result["tasks"]]==list(fixture.DEVELOPMENT_IDS)
    for task in result["tasks"]:
        assert len(task["reference"])==13
        for design in task["designs"]:
            assert len(design["waypoints"])==13
            for ref,record in zip(task["reference"],design["waypoints"]):
                t = forward_kinematics(arms[design["role"]],record["q_rad"]).tool
                pos = np.linalg.norm(t[:3,3]-ref["position_base_m"])
                angle = Rotation.from_matrix(t[:3,:3].T @ ref["rotation_base"]).magnitude()
                assert record["position_error_m"]==pytest.approx(pos,abs=1e-12)
                assert record["solved"]==(pos<=1e-7 and angle<=1e-7)
            if design["solved_knots"]==13:
                assert len(design["kinematics"]["joints"])==6
            else:
                assert design["kinematics"]["failed_waypoints"]


def test_digest_and_split_guards_precede_any_solve(monkeypatch):
    raw = (fixture.ROOT/"embodiment-task-family-v1.json").read_bytes()
    with pytest.raises(ValueError,match="file digest"):
        fixture.load_spec(raw+b" ")
    spec = fixture.load_spec(raw)
    monkeypatch.setattr(fixture,"solve_path",lambda *args:pytest.fail("out-of-scope IK"))
    with pytest.raises(ValueError,match="development"):
        fixture.evaluate_task({"task_id":"forbidden","split":"reserved"},spec,[])
    arms = list(fixture.frozen_arms())
    monkeypatch.setattr(fixture,"frozen_arms",lambda:arms[:1])
    with pytest.raises(ValueError,match="Both frozen designs"):
        fixture.study()


def test_retains_each_failed_knot(monkeypatch):
    spec = fixture.load_spec((fixture.ROOT/"embodiment-task-family-v1.json").read_bytes())
    task = next(t for t in spec["tasks"] if t["task_id"]==fixture.DEVELOPMENT_IDS[0])
    monkeypatch.setattr(fixture,"solve_path",lambda arm,reference:[
        dict(index=r["index"],solved=r["index"] not in (3,8)) for r in reference])
    result = fixture.evaluate_task(task,spec,list(fixture.frozen_arms()))
    for design in result["designs"]:
        assert len(design["waypoints"])==13
        assert design["kinematics"]["failed_waypoints"]==[3,8]
        assert not design["kinematics"]["joints"]
