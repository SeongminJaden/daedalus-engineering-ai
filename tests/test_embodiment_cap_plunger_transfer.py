import math
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_cap_plunger_transfer as evaluator
    return evaluator


def test_single_target_and_censoring(study, monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("Abstained query reached downstream solver")
    monkeypatch.setattr(study.sim.source.radial.bc, "solve_position", unexpected)
    monkeypatch.setattr(study.loaded, "movement", unexpected)
    report = study.audit()
    p = report["protocol"]
    assert p["goal_m"] == [.456, .214, .103]
    assert p["ticks"] == 64 and p["payload_kg"] == .150
    assert study.io.digest(p) == report["protocol_sha256"] == "53ba11cbfc1360df1bab1d791f15b3853325a923301b643058772cf44cb0a96e"
    assert report["spacing"]["historical_gap_m"] == math.dist(p["goal_m"],report["spacing"]["nearest_historical_m"])
    assert report["spacing"]["eligible"] and report["training_delta_gap_m"] > .004
    assert not report["historical_overlap"]
    assert report["action"]["command_m"] is None and report["status"] == "abstained"
    assert all(report[k] is None for k in ("ik","forecast","run"))
    assert report["assessment"]["passed"] is None and report["assessment"]["metrics"] is None


def test_changed_handoff_rejected(study):
    src = study.io.pinned(study.NOMINAL)
    src["release"] = dict(src["release"],qd_rad_s=[0.0]*6)
    with pytest.raises(ValueError,match="handoff"):
        study.verify_release(src)
