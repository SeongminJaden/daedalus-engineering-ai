import json
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def study():
    limit = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(3000,limit))
        from projects.manipulator import embodiment_guide_rail_wall_commission
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_guide_rail_wall_commission


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("GUIDE_RAIL_COMMISSION_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_phase_continuity_and_release(study,report):
    donor = study.io.pinned(study.source.NOMINAL)
    state = {k:donor["commissioning"]["movement"]["trace"][0][k] for k in study.source.base.STATE}
    for name in ("movement","hold"):
        phase = report["phases"][name]
        if state is None:
            assert phase is None
            continue
        assert study.io.digest(phase["trace"]) == phase["trace_sha256"]
        assert all(phase["trace"][0][k] == v for k,v in state.items())
        gates = list(study.source.parent.commissioning.MOTION_GATES)
        if name == "hold":
            gates += ["terminal_joint","terminal_speed","tracking"]
        caps = report["protocol"]["caps"]
        passed = (all(phase["checks"].get(k) is True for k in gates)
                  and phase["stress_pa"]<=caps["stress_pa"] and phase["peak_requested_nm"]<=caps["requested_torque_nm"]
                  and report["identity"]["mass_kg"]<=caps["mass_kg"])
        state = {k:phase["trace"][-1][k] for k in study.source.base.STATE} if passed else None
    assert state == report["release"]
    if state is None:
        assert report["leg"] is None and report["mark_status"] == "blocked_commissioning"
    else:
        assert state != donor["release"] and study.io.digest(state)==report["release_sha256"]


def test_physical_outcome_and_controls(study,report):
    old = study.io.pinned(study.PARENT)
    for label,wall in (("nominal_own_release",3.56),("changed_common_start",3.66)):
        row, = [r for r in old["rows"] if r["section_mm"][2] == wall]
        assert report["controls"][label]["trace_sha256"] == row["run"]["trace_sha256"]
        assert report["controls"][label]["stress_pa"] == row["run"]["stress_pa"]
    leg = report["leg"]
    if leg and leg["run"]:
        trace = leg["run"]["trace"]
        assert all(trace[0][k] == v for k,v in report["release"].items())
        assert leg["forecast"]["allow"] is True
        assert leg["assessment"]["trace_sha256"] == study.io.digest(trace)
        assert leg["assessment"]["metrics"]["stress_pa"] == max(b["stress_pa"] for b in leg["run"]["beam"])
        assert leg["training_gap_m"]>=.004
