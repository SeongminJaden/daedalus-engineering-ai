import json
import math
import os
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_joint_demo_ik_duration as sim


@pytest.fixture(scope="module")
def report():
    path = os.environ.get("DAEDALUS_MATCHED_START_REPORT")
    parent = sim.load_reference(path) if path else sim.parent.study()
    return sim.study(parent)


def test_deadline_pairing_and_shared_initial_interval(report):
    for c in report["cases"]:
        for branch in ("copied", "ik"):
            results = c[branch]
            old, new, ticks = results["original"], results["doubled"], results["doubled_control_ticks"]
            assert old["initial"] == new["initial"]
            assert [s["goal_id"] for s in old["deadlines"]] == [s["goal_id"] for s in new["deadlines"]]
            assert [s["time_s"] for s in new["deadlines"]] == [2*s["time_s"] for s in old["deadlines"]]
            assert new["deadlines"][-1]["status"] == "source_rejected"
            assert new["deadlines"][-1]["rejected_joints"] == ["j3_elbow"]
            assert new["issued_commands"] == 2*old["issued_commands"]
            assert new["goal_passes"] == sum(bool(s["achieved"] and s["achieved"]["goal_pass"])
                                             for s in new["deadlines"])
            if old["issued_commands"]:
                assert ticks[1]["achieved"]["q_rad"] == old["deadlines"][1]["achieved"]["q_rad"]
                assert ticks[1]["reference_q_rad"] == ticks[0]["reference_q_rad"]
            else:
                assert [s["status"] for s in new["deadlines"]] == ["no_reference"]+["blocked_suffix"]*3+["source_rejected"]
                assert new["illustrative_beam_screen"] is None


def test_independent_held_setpoint_feedback_and_final_error(report):
    c = report["cases"][2]
    arm = sim.parent.source._changed_forearm_length(sim.parent.source.build_arm(), .02)
    ticks = c["ik"]["doubled_control_ticks"]
    repeat = ticks[1]
    q, v = [np.asarray(repeat["achieved"][k]) for k in ("q_rad","qd_rad_s")]
    accel = 36.*(np.asarray(ticks[0]["reference_q_rad"])-q)-12.*v
    expected = sim.parent.servo.dynamics.inverse_dynamics(arm, q, v, accel, 2700.)
    np.testing.assert_allclose(repeat["command"]["applied_nm"], np.clip(expected,-10,10))
    final = ticks[-2]
    err = math.dist(forward_kinematics(arm,final["achieved"]["q_rad"]).tool_position(),final["goal_m"])
    assert err == pytest.approx(c["ik"]["doubled"]["final_valid_goal_error_m"])
    assert err < c["ik"]["original"]["final_valid_goal_error_m"]


def test_tampering_rejected_before_replay(tmp_path,monkeypatch):
    path=tmp_path/"changed.json"
    path.write_text(json.dumps({"cases":[]}))
    monkeypatch.setattr(sim.parent, "run", lambda *args: pytest.fail("Replayed invalid input"))
    with pytest.raises(ValueError,match="source hash"):
        sim.load_reference(path)
    with pytest.raises(ValueError,match="reference mismatch"):
        sim.study({"cases":[]})


def test_reproduction_and_tradeoff(report):
    assert sim.rows_digest(report) == "f8c1f0a091d4143b0c612d739faf48193d95e23fbac4e4d66a39cd1bb3968c52"
    assert report["cases"][1]["copied"]["doubled"]["goal_passes"] == 3
    long = report["cases"][2]["ik"]
    assert long["original"]["illustrative_beam_screen"] is True
    assert long["doubled"]["illustrative_beam_screen"] is False
    assert long["doubled"]["clipped_commands"] == 0
