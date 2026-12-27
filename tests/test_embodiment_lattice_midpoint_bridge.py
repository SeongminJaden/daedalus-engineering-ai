import copy
import math
import pytest
from projects.manipulator import embodiment_lattice_midpoint_bridge as study


def test_midpoint_screen_precedes_inference(monkeypatch):
    def unexpected(*_):
        pytest.fail("Excluded midpoint invoked paired policy execution")
    monkeypatch.setattr(study.strata.previous,"execute",unexpected)
    r = study.audit()
    p = r["protocol"]
    assert study.io.digest(p) == r["protocol_sha256"]
    assert p["screen"]["xyz_mm"] == [462.5,207.5,57.5]
    assert p["screen"]["failed"] == ["historical_goal"]
    assert math.dist(p["midpoint_m"],p["nearest_historical_goal_m"]) == p["screen"]["historical_goal_gap_m"]
    assert .009 < p["screen"]["historical_goal_gap_m"] < p["minimum_historical_gap_m"] == .020
    assert r["unique_plant_runs"] == 0
    prior = study.io.pinned(study.REVERSE)
    for row, old in zip(r["rows"],prior["rows"],strict=True):
        assert row["status"] == "geometry_excluded" and row["midpoint"] is None
        assert row["final_goal_physical_passed"] is None
        assert row["start"]["release_sha256"] == study.io.digest(old["state"])
        assert row["predecessor_trace_sha256"] == old["branches"]["frozen"]["first"]["trace"]


def test_rejects_velocity_reset():
    original = study.io.pinned(study.strata.CONTROL)
    prior = study.io.pinned(study.REVERSE)
    starts, *_ = study.strata.lattice.geometry_inputs()
    row = copy.deepcopy(prior["rows"][0])
    row["state"]["qd_rad_s"] = [0.] * 6
    with pytest.raises(ValueError,match="achieved"):
        study.verified_start(row,original["rows"][0],original["registration"],starts[0])
