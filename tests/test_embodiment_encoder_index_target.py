import pytest
from projects.manipulator import embodiment_encoder_index_target as fixture


def test_one_fixed_index_face():
    assert fixture.goal()==[.54,.22,.095]
    assert fixture.CLOCK==64


def test_separation_and_failed_endpoint_blocks_dynamics(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("An ineligible stationary posture cannot authorize movement")
    monkeypatch.setattr(fixture.route.drain.loaded.timed.prior.mass_plant,"movement",forbidden)
    report=fixture.report()
    assert report["plan_sha256"]==fixture.io.digest(report["plan"])
    assert len(report["rows"])==4
    for row in report["rows"]:
        gate=row["admission"]
        assert gate["admitted"] and gate["historical_goal_gap_m"] >= .020
        assert min(gate["training_delta_gap_m"],gate["training_goal_gap_m"]) >= .004
        checks=row["endpoint"]["checks"]
        assert row["status"]=="static_failed" and row["run"] is None
        assert not checks["stress"] and not checks["holding"]
        assert checks["mass"]==(row["design"]=="short")
        assert checks["position"]==(row["policy"]=="radial")
        assert (row["start_kind"]=="achieved")==(row["design"]=="short")
