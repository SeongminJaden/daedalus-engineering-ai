import json
import pytest
from projects.manipulator import embodiment_behavior_clone_calibrated_task as m


def test_exact_control_replay_unchanged():
    assert m.control.study() == m.fb.dynamics.load(m.CONTROL,m.CONTROL_SHA)


def test_mass_state_and_per_knot_checks():
    archive = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-calibrated-task-v1.json").read_text())
    m.fb.bc.verify(archive)
    frozen = m.fb.dynamics.load(m.SOURCE,archive["source_sha256"])
    exact = m.fb.dynamics.load(m.CONTROL,archive["exact_control_sha256"])
    for label in ("low","high"):
        row,release = archive["cases"][label],frozen["cases"][label]
        assert row["controller_payload_kg"] == release["controller_payload_kg"]
        assert row["initial_state"] == release["loaded"]["release_state"]
        t = row["task"]
        assert t["control_tick_q_rad"][0] == row["initial_state"]["q_rad"]
        assert t["trace"][0]["speed_m_s"] == pytest.approx(release["verification"]["terminal_speed_m_s"])
        assert len(t["control_tick_q_rad"]) == 73 and t["control_tick_q_rad"][-1] == row["last_state"]["q_rad"]
        assert t["knot_checks"]["passes_each"] == [True]*4 and all(t["checks"].values())
        assert t["clipped_updates"] == 0
        assert row["minus_exact"] == m.control.prior.difference(t,exact["task"])
