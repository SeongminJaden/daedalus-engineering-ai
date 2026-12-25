import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_seed_paths as study


def read():
    return json.loads(study.ARCHIVE.read_bytes())


def test_regeneration_and_control():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    d=read()
    source=study.radial.previous.pinned(study.commission.ARCHIVE,study.PARENT)
    assert [r["seed_rad"] for r in d["seeds"]]==[r["seed_rad"] for r in source["seed_rows"]]
    assert d["decision"]==source["subgoals"][0]["decision"]
    assert d["control"]["endpoint"]["failed_pairs"][0]["common_volume_mm3"]==23.76905846


def test_selection_and_barriers():
    d=read()
    rows=d["seeds"]
    assert [r["name"] for r in rows if r["passes"]]==["wrist_pitch_minus","wrist_pitch_plus"]
    assert d["selected_endpoint"]=="wrist_pitch_plus" and d["selected_sampled_connection"]=="wrist_pitch_minus"
    plus=next(r for r in rows if r["name"]=="wrist_pitch_plus")
    assert plus["path"]["summary"]["failure_by_check"]["stress"]==list(range(9,16))
    assert study.choose([plus],True) is None


def test_reconstruct_selected_connection():
    d=read()
    r=next(r for r in d["seeds"] if r["name"]==d["selected_sampled_connection"])
    arm=study.transfer.wall.section_arm(study.radial.bc._changed_forearm_length(study.radial.bc.build_arm(),-.02),(40,80,3.5))
    end=r["ik"]["retarget_q_rad"]
    assert math.dist(forward_kinematics(arm,end).tool_position(),d["decision"]["command_m"])<=.0001
    samples=r["path"]["samples"]
    assert len(samples)==17
    for i,s in enumerate(samples):
        assert all(s["checks"].values()) and s["pair_count"]==10 and s["min_gap_mm"]>0
        assert s["q_rad"]==pytest.approx([a+(b-a)*i/16 for a,b in zip(d["start_q_rad"],end)])
    critical=min(samples,key=lambda s:s["min_gap_mm"])
    pairs=study.transfer.settled.physics.schedule.stock_evaluator(arm)(dict(tick=critical["index"],q_rad=critical["q_rad"]))["pairs"]
    assert study.radial.bc._digest(pairs)==critical["stock_sha256"]
