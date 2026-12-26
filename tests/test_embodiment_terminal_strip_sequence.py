import json
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_terminal_strip_sequence
    return embodiment_terminal_strip_sequence


def test_handoff_integrity_and_failure(study):
    parent = study.io.pinned(study.FIRST)
    c = parent["cases"]["40x80x3.56"]
    p = parent["protocol"]["body"]
    first = c["trials"][0]
    assert study.handoff(c,p) == first["result"]["handoff"]
    first["result"]["handoff"]["qd_rad_s"][0] += .01
    with pytest.raises(ValueError, match="handoff"):
        study.handoff(c,p)
    first.update(run=None,status="abstained")
    assert study.handoff(c,p) is None


def test_continuity_original_deadlines_and_gate_witnesses(study):
    path = os.getenv("TERMINAL_SEQUENCE_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.audit()
    parent = study.io.pinned(study.FIRST)
    assert report["sequential_deadlines_s"] == [.5,1.]
    assert report["protocol"] == parent["protocol"]
    for name, c in report["cases"].items():
        a, independent = parent["cases"][name]["trials"]
        assert a["run"]["trace_sha256"] == c["first_trace_sha256"]
        assert independent["run"]["trace_sha256"] == c["independent_second_trace_sha256"]
        leg = c["second"]
        assert leg["goal_m"] == independent["goal_m"]
        assert leg["start"] != independent["start"]
        for k,v in leg["start"].items():
            assert v == a["run"]["trace"][-1][k]
        if leg["run"]:
            run = leg["run"]
            assert all(run["trace"][0][k] == v for k,v in leg["start"].items())
            assert run["trace_sha256"] == study.io.digest(run["trace"])
            peak = max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
            stress = max(r["stress_pa"] for r in run["beam"])
            assert (peak,stress) == (run["peak_requested_nm"],run["stress_pa"])
            caps = report["protocol"]["body"]["caps"]
            assert c["route_passed"] == (all(run["checks"].values()) and peak <= caps["requested_torque_nm"]
                                         and stress <= caps["stress_pa"] and c["identity"]["mass_kg"] <= caps["mass_kg"])
        else:
            assert not c["route_passed"]
