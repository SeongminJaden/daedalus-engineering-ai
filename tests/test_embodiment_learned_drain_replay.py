import pytest
from projects.manipulator import embodiment_learned_drain_replay as replay


def test_same_start_distinct_command_and_gate(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Static task goal miss must withhold movement")
    monkeypatch.setattr(replay.route.drain.loaded.timed.prior.mass_plant, "movement", unexpected)
    out = replay.report()
    assert out["comparison"]["eligible"] and out["status"] == "withheld_static"
    assert out["start_static"]["eligible"] and out["command_ik_error_m"] < 1e-6
    assert out["target_static"]["error_m"] == pytest.approx(.00896808, abs=1e-7)
    assert [k for k,v in out["target_static"]["checks"].items() if not v] == ["position"]
    assert out["run"] is None and out["checks"] is None
    assert out["radial"]["status"] == "passed" and all(out["radial"]["checks"].values())
    assert out["radial"]["terminal_tracking_error_m"] < .001
    assert out["radial"]["command_m"] != out["command_m"]


def test_velocity_handoff_and_trace_seal():
    trace = [{"q_rad":[1.], "qd_rad_s":[.5]}]
    run = dict(trace=trace, trace_sha256=replay.io.digest(trace))
    with pytest.raises(ValueError):
        replay.verify_trace(run, dict(q_rad=[1.], qd_rad_s=[0.]))
    trace[0]["qd_rad_s"] = [0.]
    with pytest.raises(ValueError):
        replay.verify_trace(run, trace[0])
