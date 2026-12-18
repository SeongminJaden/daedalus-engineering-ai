import json

import pytest
from projects.manipulator import embodiment_fixture_reserved as reserved


def spec():
    return reserved.load_spec((reserved.ROOT/"embodiment-task-family-v1.json").read_bytes())


def test_reserved_guard_and_failed_knots_are_retained(monkeypatch):
    manifest=spec()
    with pytest.raises(ValueError,match="reserved slot"):
        reserved.evaluate(manifest["tasks"][0],manifest,[])
    task=next(t for t in manifest["tasks"] if t["split"]=="reserved")
    with pytest.raises(ValueError,match="digest"):
        reserved.evaluate(dict(task,task_sha256="wrong"),manifest,[])
    monkeypatch.setattr(reserved,"solve_path",lambda arm,ref:[
        dict(solved=(i!=6),index=i,q_rad=[0.]*6) for i in range(len(ref))])
    result=reserved.evaluate(task,manifest,[("candidate",{"design_sha256":"synthetic"},None)])
    row=result["designs"][0]
    assert len(row["waypoints"])==13 and row["kinematics"]["failed_waypoints"]==[6]
    assert row["loads"]["status"]=="unassessed" and not row["qualified_for_replay"]


def test_closed_loop_unassessed_and_archive_has_all_designs_and_tasks():
    doc=json.loads((reserved.ROOT/"embodiment-fixture-reserved-v1.json").read_text())
    assert tuple(t["task_id"] for t in doc["tasks"])==reserved.RESERVED_IDS
    assert doc["closed_loop_status"]=="unassessed" and doc["selection_sha256"]==reserved.SELECTION_SHA256
    for t in doc["tasks"]:
        assert t["split"]=="reserved"
        assert {r["design_sha256"] for r in t["designs"]}=={doc["selected_design_sha256"],doc["reference_design_sha256"]}
        for r in t["designs"]:
            assert len(r["waypoints"])==13
            if r["kinematics"]["status"]=="pass":
                assert r["loads"]["site_count"]==108
                assert [s["payload_kg"] for s in r["loads"]["load_screens"]]==[.50,.55]
            else:
                assert r["loads"]["status"]=="unassessed"


def test_corrupt_lock_rejected_before_solving(monkeypatch):
    monkeypatch.setattr(reserved,"SELECTION_SHA256","bad")
    with pytest.raises(ValueError,match="digest"):
        reserved.study()
