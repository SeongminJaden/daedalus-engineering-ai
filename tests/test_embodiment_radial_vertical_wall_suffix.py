import json
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_wall_suffix as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_handoff_schedule_and_gating():
    d=read()
    prior=study.paths.radial.previous.pinned(study.prefix.ARCHIVE,study.PARENT)
    run=prior["rows"][-1]["run"]
    assert d["handoff"]=={k:run["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    assert d["prefix_terminal_trace_sha256"]==study.prefix.timing.digest(run["trace"])
    assert [r["deadline_s"] for r in d["rows"]]==[5.25,6.5,7.75]
    assert [r["goal_m"] for r in d["rows"]]==[s["goal_m"] for s in prior["successors"]]
    assert [r["status"] for r in d["rows"]]==["static_endpoint_failed","blocked","blocked"]
    assert all(r["run"] is None and r["path"] is None for r in d["rows"])
    assert all(r["request"] is None and r["decision"] is None and r["ik"] is None for r in d["rows"][1:])
    assert d["final_waypoint_passed"] is False


def test_independent_material_overlap():
    d=read()
    arm=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,4))
    row=d["rows"][0]
    assert row["request"]["tool_xyz"]==forward_kinematics(arm,d["handoff"]["q_rad"]).tool_position().tolist()
    assert row["decision"]["status"]=="issued"
    candidate=row["ik"]
    assert candidate["seed_rad"]==d["handoff"]["q_rad"] and not candidate["passes"]
    assert [k for k,v in candidate["checks"].items() if not v]==["clearance"]
    pairs=study.prefix.timing.physics.schedule.stock_evaluator(arm)(dict(tick=0,q_rad=candidate["ik"]["retarget_q_rad"]))["pairs"]
    assert pairs==candidate["stock"] and len(pairs)==10
    failed,=[p for p in pairs if p["status"]!="positive_gap"]
    assert failed["pair"]==["base_column","forearm"] and failed["common_volume_mm3"]==pytest.approx(157.76218267)


def test_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
