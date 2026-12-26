import hashlib
import math

import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_inspection_rack_transfer
    return embodiment_inspection_rack_transfer


def test_historical_distance_and_training_separation_both_apply(study):
    train = [dict(goal_m=[.08,0,0])]
    rows = study.separation([[.019,0,0],[.020,0,0],[.079,0,0]], ([[0,0,0]], []), train)
    assert [s["eligible"] for s in rows] == [False,True,False]


def test_reproduction_and_no_ik_fallback(study):
    d = study.audit()
    assert hashlib.sha256(study.io.io.prior.encoded(d).encode()).hexdigest() == "953a2f5fb9e908c3e14db5c25ddfc3a3ed3fc7807f06f8410d0ccfa5b2fa1f4f"
    assert d["fixture_eligible"] and d["bank_goal_count"] == 170
    p = d["protocol"]
    assert p["goals_m"] == [[.410,.230,.085],[.410,.230,.110]]
    for row in d["spacing"]:
        assert math.dist(row["nearest_historical_m"],row["goal_m"]) == row["historical_gap_m"] > .060
    for c in d["cases"].values():
        first,second = [r["policy"] for r in c["legs"]]
        assert first["status"] == "abstained" and first["decision"]["margin_m"] > .05
        assert first["run"] is None and first["decision"]["command_m"] is None
        assert second["status"] == "blocked_predecessor" and second["decision"] is None and second["run"] is None
        assert not c["route_passed"]
        for r,goal in zip(c["legs"],p["goals_m"],strict=True):
            e = r["static_endpoint"]
            assert all(e["checks"].values()) and len(e["stock_pairs"]) == 10
            assert math.dist(goal,e["tcp_m"]) == e["error_m"] < .0001
            assert max(map(abs,e["load"]["holding_nm"])) < p["caps"]["requested_torque_nm"]
