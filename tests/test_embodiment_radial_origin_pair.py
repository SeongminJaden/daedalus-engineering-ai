import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_origin_pair as study


def inputs():
    report = json.loads(study.ARCHIVE.read_bytes())
    parent = study.radial.previous.pinned(study.transfer.ARCHIVE,study.choice.SHA)
    frozen = study.radial.previous.pinned(study.radial.ARCHIVE,study.first.RADIAL_SHA)
    return report,parent,frozen


def test_matched_design_lineage_and_split():
    report,parent,frozen = inputs()
    assert report["task"] == parent["task"] and report["task"]["xyz_m"][0] == [.475,.2,.04]
    assert report["model_sha256"] == study.digest(frozen["model"])
    assert set(r["family"] for r in frozen["model"]["training_rows"]) == {"terrace","dogleg"}
    for name,case in report["cases"].items():
        p = parent["cases"][name]
        assert case["handoff"] == p["hold"]["terminal"]
        assert case["residual_sites_sha256"] == study.digest(p["sites"])
        assert case["design_sha256"] == p["properties"]["design_sha256"]
        assert case["seed_id"] == p["selected"]


def test_each_request_state_continuity_and_blocking():
    report,_,frozen = inputs()
    for name,case in report["cases"].items():
        donor = study.radial.bc._changed_forearm_length(study.radial.bc.build_arm(),-.02 if name=="short" else 0.)
        arm = study.transfer.wall.section_arm(donor,(40,80,3.5))
        state = case["handoff"]
        active = True
        for i,row in enumerate(case["sites"]):
            assert row["goal_m"] == report["task"]["xyz_m"][i+1]
            assert row["deadline_s"] == 3+i*.5
            if not active:
                assert row["status"] == "blocked" and row["request"] is None and row["run"] is None
                continue
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            assert row["request"]["tool_xyz"] == tool
            assert row["decision"] == study.radial.predict(frozen["model"],tool,row["goal_m"])
            run = row["run"]
            for k in ("q_rad","qd_rad_s","reference_q_rad"):
                assert run["start"][k] == state[k]
            state = run["terminal"]
            error = math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),row["goal_m"])
            assert run["metrics"]["error_m"] == pytest.approx(error,abs=1e-14)
            active = all(run["checks"].values())
            assert row["status"] == ("passed" if active else "failed")
        assert case["sequence_pass"] == active


def test_independent_failed_phase_regeneration():
    report,_,_ = inputs()
    case = report["cases"]["nominal"]
    row, = [r for r in case["sites"] if r["status"]=="failed"]
    start = case["handoff"] if row["site"]==1 else case["sites"][row["site"]-2]["run"]["terminal"]
    donor = study.radial.bc.build_arm()
    arm = study.transfer.wall.section_arm(study.radial.bc._changed_forearm_length(donor,0.),(40,80,3.5))
    run = study.first.settled.phase(arm,study.first.settled.physics.schedule.stock_evaluator(arm),start,
                                     row["ik"]["retarget_q_rad"],row["goal_m"],report["limits"],row["run"]["start_tick"])
    assert run == row["run"]
