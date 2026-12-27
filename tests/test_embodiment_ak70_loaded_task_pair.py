import pytest
from projects.manipulator import embodiment_ak70_loaded_task_pair as study


@pytest.mark.parametrize("stop", ["movement", "hold"])
def test_changed_payload_and_failed_commissioning_block_both_tasks(monkeypatch, stop):
    nominal = study.io.pinned(study.source.AK70)
    phases = []
    def synthetic_failure(arm, controller, stock, state, target, goal, ticks, rotor, protocol, *, mass):
        assert arm is controller and mass == .110
        phase = "movement" if ticks == 64 else "hold"
        phases.append(phase)
        run = nominal["commissioning"][phase]["run"].copy()
        if phase == stop:
            run["peak_requested_nm"] = nominal["plan"]["caps"]["requested_torque_nm"] + 1
        return run
    monkeypatch.setattr(study.enc.route.drain.loaded.timed.prior.mass_plant, "movement", synthetic_failure)
    monkeypatch.setattr(study.cube.adapter, "predict", lambda *a,**k: pytest.fail("Blocked task queried policy"))
    result = study.report()
    assert phases == (["movement"] if stop == "movement" else ["movement","hold"])
    assert result["release"] is None
    assert result["commissioning"][stop]["failures"] == ["requested_torque_nm"]
    assert all(row == dict(status="blocked_commissioning",run=None,checks=None) for row in result["tasks"].values())
