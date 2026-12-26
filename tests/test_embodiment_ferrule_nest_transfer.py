import json
import os
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_ferrule_nest_transfer
    return embodiment_ferrule_nest_transfer


def test_authored_pair_and_frozen_choice(study):
    development = study.io.pinned(study.previous.transfer.CHOICE)
    protocol = study.seal(development)
    assert protocol["body"]["goals_m"] == [[.450,.188,.039],[.456,.180,.045]]
    assert protocol["sha256"] == study.io.digest(protocol["body"])
    development["selected"] = "50x70x3.5"
    with pytest.raises(ValueError, match="choice"):
        study.seal(development)


def test_full_denominator_and_handoff_or_block(study):
    path = os.getenv("FERRULE_REPORT")
    d = json.loads(Path(path).read_text()) if path else study.audit()
    p = d["protocol"]["body"]
    assert len(set(p["releases"].values())) == 2
    assert min(d["historical_goal_gap_m"]) > 1e-10
    for name,c in d["cases"].items():
        state = c["legs"][0]["start"]
        assert study.io.digest(state) == p["releases"][name]
        for leg,goal in zip(c["legs"],p["goals_m"],strict=True):
            assert leg["start"] == state and leg["goal_m"] == goal
            if state is None:
                assert leg["status"] == "blocked_predecessor" and leg["run"] is None
                continue
            run = leg["run"]
            if run is None:
                assert leg["status"] != "passed"
                state = None
                continue
            assert min(leg["spacing_m"].values()) >= .004
            assert study.io.digest(run["trace"]) == run["trace_sha256"]
            assert all(run["trace"][0][k] == v for k,v in state.items())
            tau = max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
            stress = max(r["stress_pa"] for r in run["beam"])
            passed = (all(run["checks"].values()) and tau <= p["caps"]["requested_torque_nm"]
                      and stress <= p["caps"]["stress_pa"] and c["identity"]["mass_kg"] <= p["caps"]["mass_kg"])
            state = {k:run["trace"][-1][k] for k in state} if passed else None
            assert leg["result"]["handoff"] == state and (leg["status"] == "passed") == passed
        assert c["route_passed"] == (state is not None)
    assert d["selected_passed"] == d["cases"][p["choice"]]["route_passed"]
