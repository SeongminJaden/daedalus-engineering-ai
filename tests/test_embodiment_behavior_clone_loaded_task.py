from copy import deepcopy
import json
import numpy as np
import pytest

from projects.manipulator import embodiment_behavior_clone_loaded_task as m


def test_unqualified_hold_cannot_enter_task():
    source = deepcopy(m.fb.dynamics.load(m.SOURCE, m.SOURCE_SHA))
    source["rows"]["matched_192"]["loaded"]["hold"]["dwell"]["ever_qualified"] = False
    with pytest.raises(ValueError, match="confirmed"):
        m.release(source)


def test_continuation_and_task_scores():
    archive = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-loaded-task-v1.json").read_text())
    m.fb.bc.verify(archive)
    source = m.fb.dynamics.load(m.SOURCE, archive["source_sha256"])
    case = source["rows"]["matched_192"]["loaded"]
    task = archive["task"]
    assert archive["initial_state"] == case["release_state"]
    assert task["control_tick_q_rad"][0] == case["release_state"]["q_rad"]
    assert task["trace"][0]["speed_m_s"] == pytest.approx(case["hold"]["trace"][-1]["speed_m_s"])
    assert task["trace"][0]["speed_m_s"] > 0
    assert len(task["control_tick_q_rad"]) == 73
    assert task["control_tick_q_rad"][-1] == archive["last_state"]["q_rad"]
    assert all(task["checks"].values()) and task["knot_checks"]["passes_each"] == [True]*4
    assert task["requested_headroom_nm"] > 0 and task["clipped_updates"] == 0
    assert all(k["rotation_error_rad"] >= 0 for k in task["knot_errors"])
    assert np.allclose([np.linalg.norm(k["task_residual_world_m"]) for k in task["knot_errors"]],
                       task["knot_checks"]["errors_m"], rtol=0, atol=1e-15)
    assert archive["loaded_minus_unloaded"] == m.prior.difference(task, archive["unloaded"])
