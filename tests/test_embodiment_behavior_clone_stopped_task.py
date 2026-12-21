import json
import pytest
from projects.manipulator import embodiment_behavior_clone_stopped_task as m


def archive():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-stopped-task-v1.json").read_text())
    m.fb.bc.verify(d)
    return d


def test_release_state_continuity_and_outcomes():
    d=archive()
    src=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    assert d["initial_state"]==src["last_state"] and d["stale_status"]=="unreached"
    task=d["task"]
    assert task["control_tick_q_rad"][0]==src["last_state"]["q_rad"]
    assert task["trace"][0]["speed_m_s"]==pytest.approx(src["final_verification"]["terminal_speed_m_s"])
    assert len(task["trace"])==73 and task["control_tick_q_rad"][-1]==d["last_state"]["q_rad"]
    for row in d["cases"].values():
        assert all(row["checks"].values()) and row["four_knots"]["passes_each"]==[True]*4
        assert row["clipped_updates"]==0 and row["minimum_sampled_gap_m"]>0


def test_clocks_and_control_archive():
    d=archive()
    old=m.fb.dynamics.load(m.REACTIVE,d["reactive_sha256"])
    assert d["cases"]["reactive"]==m.summary(old["task"],old["corrected_cycle"]["completed_cycle_s"])
    assert d["cases"]["direct"]["cycle_s"]==(96+40+72)/48
    assert d["cases"]["stopped"]["cycle_s"]==(82+30+51+41+72)/48
    assert d["acquisition_assumption"]["break_even_total_acquisition_vs_reactive_s"]==.625
    assert d["acquisition_assumption"]["adjusted_stopped_cycle_s"]==pytest.approx(5.85)
