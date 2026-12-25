import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_commission as study


def report():
    return json.loads(study.ARCHIVE.read_bytes())


def test_byte_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_release_seed_and_clock_blocking():
    data=report()
    assert [r["passes"] for r in data["seed_rows"]]==[True,True,True,False]
    assert data["selected"]=="original" and len(data["preparation"]["samples"])==17
    assert data["preparation"]["summary"]["sampled_pass"]
    rows=data["subgoals"]
    assert [r["authored_tick"] for r in rows]==[8,16,24,32,40,48]
    assert [(rows[i]["source_reference_s"],rows[i]["authored_time_s"]) for i in (2,5)]==[(.7,.75),(1.4,1.5)]
    assert rows[0]["status"]=="failed" and rows[0]["decision"]["status"]=="issued"
    assert all(r["status"]=="blocked" and r["request"] is None and r["endpoint"] is None for r in rows[1:])
    assert data["dynamic_handoff"] is None and data["dynamic_tracking"] is None


def test_independent_fk_and_exact_stock_overlap():
    data=report()
    arm=study.transfer.wall.section_arm(study.radial.bc._changed_forearm_length(study.radial.bc.build_arm(),-.02),(40,80,3.5))
    start=next(r["ik"]["retarget_q_rad"] for r in data["seed_rows"] if r["name"]==data["selected"])
    row=data["subgoals"][0]
    assert row["request"]["tool_xyz"]==forward_kinematics(arm,start).tool_position().tolist()
    endpoint=row["endpoint"]
    pairs=study.transfer.settled.physics.schedule.stock_evaluator(arm)(dict(tick=8,q_rad=endpoint["q_rad"]))["pairs"]
    failed=[p for p in pairs if p["status"]!="positive_gap"]
    assert len(pairs)==10 and failed==endpoint["failed_pairs"]
    assert failed[0]["pair"]==["base_column","forearm"] and failed[0]["common_volume_mm3"]==pytest.approx(23.76905846)
    assert math.dist(forward_kinematics(arm,endpoint["q_rad"]).tool_position(),row["goal_m"])==pytest.approx(row["rigid_goal_error_m"])
