import json
import pytest
from projects.manipulator import embodiment_behavior_clone_thin_task as m


def test_distinct_geometry_and_continuous_state():
    trial = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-thin-task-v1.json").read_text())
    m.fb.bc.verify(trial)
    access = m.fb.dynamics.load(m.SOURCE,trial["source_sha256"])
    assert trial["plant_sha256"] == trial["controller_sha256"] == access["sections"]["2"]["arm_sha256"]
    assert trial["control_plant_sha256"] == access["sections"]["3"]["arm_sha256"] != trial["plant_sha256"]
    initial = access["thin"]["loaded"]["release_state"]
    assert initial == trial["initial_state"]
    task = trial["task"]
    assert task["control_tick_q_rad"][0]==initial["q_rad"]
    assert task["trace"][0]["speed_m_s"] == pytest.approx(access["thin"]["verification"]["terminal_speed_m_s"])
    assert len(task["trace"])==73 and task["control_tick_q_rad"][-1]==trial["last_state"]["q_rad"]
    assert task["knot_checks"]["passes_each"]==[True]*4 and all(task["checks"].values())
    assert task["clipped_updates"]==0
    control = m.fb.dynamics.load(m.matched.CONTROL,trial["control_sha256"])
    assert trial["thin_minus_control"] == m.matched.control.prior.difference(task,control["task"])


def test_unchanged_arm_cannot_claim_thin_hash():
    access = m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    with pytest.raises(ValueError,match="Changed plant"):
        m.matched.control.run_task(None,.25,access["sections"]["2"]["arm_sha256"])
