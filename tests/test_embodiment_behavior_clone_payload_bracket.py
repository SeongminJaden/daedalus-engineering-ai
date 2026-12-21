import json
import numpy as np
import pytest
from core.assembly import forward_kinematics, position_jacobian
from projects.manipulator import embodiment_behavior_clone_payload_bracket as m


def archive():
    data = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-payload-bracket-v1.json").read_text())
    m.fb.bc.verify(data)
    return data


def test_matched_control_and_schedule():
    data = archive()
    source = m.fb.dynamics.load(m.continuation.SOURCE, data["source_sha256"])
    assert data["plant_sha256"] == source["plant_sha256"]
    assert data["cases"]["250g"] == source["rows"]["matched_192"]
    assert data["plant_payload_kg"] == .25
    assert data["plant_hz"] == 192 and data["controller_hz"] == 48
    assert data["approach_ticks"] == 96 and data["hold_budget_ticks"] == 72


@pytest.mark.parametrize("label,mass", [("225g", .225), ("275g", .275)])
def test_continuation_clock_and_terminal_state(label, mass):
    data = archive()
    case = data["cases"][label]
    assert case["controller_payload_kg"] == mass
    approach, hold = (case["loaded"][key] for key in ("approach", "hold"))
    assert approach["termination"] == "complete" and len(approach["trace"]) == 97
    assert hold["trace"][0]["speed_m_s"] == pytest.approx(approach["trace"][-1]["speed_m_s"])
    assert hold["termination"] == "budget_exhausted" and len(hold["trace"]) == 73
    assert not hold["dwell"]["ever_qualified"] and "release_state" not in case["loaded"]
    assert hold["trace"][-1]["position_norm_m"] > .0005 and hold["trace"][-1]["speed_m_s"] < .001
    assert all(p["clearance"]["observed_sampled_pass"] and p["clipped_updates"] == 0 for p in (approach, hold))
    assert (data["comparison"][label]["task_status"] == "eligible") == hold["dwell"]["ever_qualified"]
    arm = m.model.source.matched.inputs()[-2]
    q, v = [np.array(case["last_state"][key]) for key in ("q_rad", "v_rad_s")]
    access = m.fb.dynamics.load(m.loaded.settle.replay.SOURCE, m.loaded.settle.replay.SOURCE_SHA)
    goal = access["routes"]["direct"]["knots_rad"][-1]
    assert np.linalg.norm(forward_kinematics(arm,q).tool_position()-forward_kinematics(arm,goal).tool_position()) == pytest.approx(hold["trace"][-1]["position_norm_m"])
    assert np.linalg.norm(position_jacobian(arm,q)@v) == pytest.approx(hold["trace"][-1]["speed_m_s"])
