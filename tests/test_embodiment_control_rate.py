import numpy as np
import pytest

from projects.manipulator import embodiment_control_rate as study


def test_partial_update_only_scores_actual_common_ticks():
    run = dict(control_trace=[dict(plant_steps=2,q_rad=[1.]),dict(plant_steps=2,q_rad=[2.]),
                              dict(plant_steps=1,q_rad=[3.])])
    assert study.tick_states(run,[0.]) == {0:[0.],1:[2.]}


def test_matched_48_and_96_hz_loaded_plant(monkeypatch):
    _,_,arm,design = next(study.qualified_designs())
    runs = []
    for hz in (48,96):
        seen = []
        def stop(self,q,tol):
            seen.append(q.copy())
            return len(seen)<8
        monkeypatch.setattr(type(arm),"within_limits",stop)
        runs.append(study.replay(arm,design,hz//6,10.,plant_substeps=192//hz,integrator="rk4"))
    coarse, fast = runs
    assert [r["plant_dt_s"] for r in runs] == [1/192]*2
    assert [r["evaluated_steps"] for r in runs] == [2,4]
    ticks, metrics = study.matched_metrics(arm,design,runs)
    assert ticks == [0,1,2]
    assert metrics[0]["tracking"]["rms_position_m"] == pytest.approx(coarse["errors"]["tracking"]["rms_position_m"])
    assert metrics[1]["interpolation"] == metrics[0]["interpolation"]
    # The 96 Hz controller's own intermediate update samples have different weighting.
    assert abs(metrics[1]["tracking"]["rms_position_m"]-fast["errors"]["tracking"]["rms_position_m"]) > 1e-9
    ignored = fast["control_trace"][0]["q_rad"]
    ignored[:] = np.zeros(6).tolist()
    assert study.matched_metrics(arm,design,runs)[1] == metrics


def test_finer_plant_uses_same_observation_times():
    trace = [dict(plant_steps=4, q_rad=[i]) for i in range(1, 5)]
    run = dict(plant_dt_s=1/384, control_trace=trace)
    assert study.tick_states(run, [0]) == {0: [0], 1: [2], 2: [4]}
    for dt in (0, 1/200, 1/24, np.nan):
        with pytest.raises(ValueError):
            study.tick_states(dict(run, plant_dt_s=dt), [0])
