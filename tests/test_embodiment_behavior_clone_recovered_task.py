import json
import pytest
from projects.manipulator import embodiment_behavior_clone_recovered_task as m


def archive():
    data=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-recovered-task-v1.json").read_text())
    m.fb.bc.verify(data)
    return data


def test_release_continuity_and_constraints():
    d=archive()
    source=m.fb.dynamics.load(m.SOURCE,d["source_sha256"])
    row=source["cases"]["corrected"]
    task=d["task"]
    assert d["initial_state"]==row["loaded"]["release_state"]
    assert task["control_tick_q_rad"][0]==d["initial_state"]["q_rad"]
    assert task["trace"][0]["speed_m_s"]==pytest.approx(row["verification"]["terminal_speed_m_s"])
    assert len(task["trace"])==73 and task["knot_checks"]["passes_each"]==[True]*4
    assert all(task["checks"].values()) and task["clipped_updates"]==0
    control=m.fb.dynamics.load(m.CONTROL,d["matched_task_sha256"])
    assert d["recovered_minus_matched"]==m.thin.matched.control.prior.difference(task,control["task"])


def test_elapsed_clock_preserves_failed_hold():
    d=archive()
    assert d["original_termination"]=="budget_exhausted"
    assert d["corrected_cycle"]["phase_ticks"]==dict(approach=96,first_hold=72,recovery=66,task=72)
    assert d["matched_cycle"]["phase_ticks"]==dict(approach=96,first_hold=40,recovery=0,task=72)
    assert d["corrected_cycle"]["completed_cycle_s"]-d["matched_cycle"]["completed_cycle_s"]==pytest.approx(98/48)
