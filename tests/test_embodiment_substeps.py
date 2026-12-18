import json

import numpy as np
import pytest

from projects.manipulator import embodiment_path_replay as model


def test_first_update_replays_one_held_torque(monkeypatch):
    _, _, arm, design = next(model.qualified_designs())
    # Stop at the second plant observation so this checks exactly one controller update.
    calls = []
    def stop_at_second_observation(self, q, tol):
        calls.append(q.copy())
        return len(calls) < 2
    monkeypatch.setattr(type(arm), "within_limits", stop_at_second_observation)
    run = model.replay(arm,design,8,2.,plant_substeps=4)
    assert run["evaluated_steps"] == 1
    assert run["evaluated_plant_steps"] == 2
    assert run["elapsed_s"] == pytest.approx(2*run["plant_dt_s"])
    command, = run["control_trace"]
    assert abs(command["applied_nm"][1]) == 2.
    q = np.array(design["waypoints"][0]["q_rad"])
    v = np.zeros(6)
    applied = np.array(command["applied_nm"])
    for actual in calls:
        m, g, c = model.point_terms(arm,q,v,.5,model.COM)
        accel = np.linalg.solve(model.mass_matrix(arm,q,2700.)+m,
                   applied - (model.inverse_dynamics(arm,q,v,np.zeros(6),2700.)+g+c))
        h = run["plant_dt_s"]
        q += h*v + .5*h*h*accel
        v += h*accel
        np.testing.assert_allclose(actual,q,rtol=0,atol=1e-14)


def test_single_step_preserves_published_replay():
    role, _, arm, design = next(model.qualified_designs())
    old = json.loads((model.ROOT/"embodiment-path-replay-v1.json").read_text())
    expected = next(c for c in old["cases"] if c["role"]==role)["runs"][1]
    current = model.replay(arm,design,8,2.,plant_substeps=1)
    for key,value in expected.items():
        assert current[key] == value


@pytest.mark.parametrize("value", [0, -1, 1.5, True])
def test_reject_invalid_substep_count(value):
    with pytest.raises(ValueError,match="positive integer"):
        model.replay(None,None,None,None,plant_substeps=value)
