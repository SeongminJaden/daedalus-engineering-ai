import json
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_arch_execution as study


def test_byte_exact_regeneration():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode() == study.ARCHIVE.read_bytes()


def test_control_parity_and_abstention():
    report = json.loads(study.ARCHIVE.read_bytes())
    parent = study.radial.previous.pinned(study.settled.ARCHIVE,study.transfer.SHA)
    case = parent["cases"]["short"]
    assert report["archived_residual"] == case["sites"]
    assert report["handoff"] == case["hold"]["terminal"]
    baseline = report["original_clone"]
    assert [s["status"] for s in baseline] == ["abstained","blocked","blocked"]
    assert all(s["run"] is None and s["ik"] is None for s in baseline)
    assert all(s["request"] is None for s in baseline[1:])


def test_actual_state_requests_and_physics():
    report = json.loads(study.ARCHIVE.read_bytes())
    original = study.radial.bc._changed_forearm_length(study.radial.bc.build_arm(),-.02)
    arm = study.transfer.wall.section_arm(original,(40,80,3.5))
    state = report["handoff"]
    for i,row in enumerate(report["radial"]):
        assert row["status"] == "passed"
        assert row["deadline_s"] == 3+i*.5
        assert row["request"]["tool_xyz"] == pytest.approx(forward_kinematics(arm,state["q_rad"]).tool_position(),abs=1e-14)
        assert row["decision"]["command_m"] == pytest.approx(row["goal_m"],abs=1e-14)
        run = row["run"]
        assert all(run["start"][k] == state[k] for k in ("q_rad","qd_rad_s","reference_q_rad"))
        assert run["min_gap_mm"] > 0 and run["failed_pairs"] == [] and all(run["checks"].values())
        assert run["metrics"]["clips"] == 0
        state = run["terminal"]
