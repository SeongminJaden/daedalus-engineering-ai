import json
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def study():
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(previous, 3000))
        from projects.manipulator import embodiment_bushing_plate_gate
    finally:
        sys.setrecursionlimit(previous)
    return embodiment_bushing_plate_gate


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("BUSHING_PLATE_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_predeclared_geometry_and_full_denominator(study, report):
    protocol = report["protocol"]
    assert study.io.digest(protocol) == report["protocol_sha256"]
    assert protocol["goals_m"] == [[.420, .206, .050], [.420, .206, .070]]
    assert protocol["task"]["ticks"] == 32
    assert [(r["section"], r["assessment"]["goal_m"]) for r in report["rows"]] == [
        (s, goal) for s in study.aspect.SECTIONS for goal in protocol["goals_m"]]
    assert all(sum(c.values()) == 4 for c in report["counts"].values())


def test_observations_and_frozen_margins(study, report):
    models = study.io.pinned(study.CALIBRATION)["models"]
    assert {s: m["sha256"] for s, m in models.items()} == report["protocol"]["models"]
    for row in report["rows"]:
        assessment, run = row["assessment"], row["ungated_run"]
        if run is None:
            assert assessment["passed"] is None and assessment["metrics"] is None
            assert set(assessment["labels"].values()) == {"unscored"}
            assert assessment["request_status"] != "issued"
            continue
        assert all(r["eligible"] for r in report["spacing"])
        assert row["training_delta_gap_m"] >= study.dev.replay.policy.SPACING
        assert study.io.digest(run["trace"]) == assessment["trace_sha256"]
        state = {k: run["trace"][0][k] for k in study.source.base.STATE}
        assert study.io.digest(state) == report["protocol"]["designs"][row["section"]]["release_sha256"]
        for section, model in models.items():
            expected = all(v >= model["body"]["offsets"][k] for k, v in row["forecast"]["margins"].items())
            assert assessment["predictions"][section] == expected
        assert assessment["passed"] == (all(run["checks"][k] for k in study.source.base.GATES)
            and run["stress_pa"] <= report["protocol"]["caps"]["stress_pa"]
            and run["peak_requested_nm"] <= report["protocol"]["caps"]["requested_torque_nm"]
            and report["protocol"]["designs"][row["section"]]["identity"]["mass_kg"] <= report["protocol"]["caps"]["mass_kg"])
