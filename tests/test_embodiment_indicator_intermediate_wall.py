import json
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def study():
    limit=sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(limit,3500))
        from projects.manipulator import embodiment_indicator_intermediate_wall
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_indicator_intermediate_wall


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_INTERMEDIATE_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_section_mass_and_full_commissioning(study,report):
    assert report["section_mm"]==[40,80,3.6]
    geo=report["properties"]
    beam=geo["beam"]
    mass=beam["length_m"]*2700*(.04*.08-(.04-.0072)*(.08-.0072))
    assert beam["mass_kg"]==pytest.approx(mass)
    assert report["identity"]["mass_kg"]==pytest.approx(.85+mass)
    assert report["identity"]["arm_sha256"]==geo["design_sha256"]
    old=study.io.pinned(study.CONTROL)
    state={k:old["phases"]["movement"]["run"]["trace"][0][k] for k in study.source.base.STATE}
    for name in ("movement","hold"):
        entry=report["phases"][name]
        if state is None:
            assert entry is None
            continue
        run=entry["run"]
        assert study.io.digest(run["trace"])==run["trace_sha256"]
        assert all(run["trace"][0][k]==v for k,v in state.items())
        assert run["source_reference_sha256"]==old["phases"][name]["run"]["source_reference_sha256"]
        state={k:run["trace"][-1][k] for k in study.source.base.STATE} if entry["released"] else None
        assert entry["released"]==(not entry["failures"])
    assert state==report["release"] and (not state or state!=old["release"])


def test_frozen_decision_and_gated_64_ticks(study,report):
    assert report["retained_choice"]==study.io.pinned(study.CONTROL)["identity"]
    assert report["task_protocol"]["payload_kg"]==.150 and report["task_ticks"]==64
    leg=report["result"]
    if not report["release"]:
        assert leg["status"]=="blocked_commissioning" and leg["run"] is None
        return
    assert study.io.digest(report["release"])==leg["release_sha256"]
    if leg["forecast"]:
        assert [r["time_s"] for r in leg["forecast"]["samples"]]==[i/32 for i in range(65)]
    if leg["run"] is None:
        assert leg["assessment"]["passed"] is None and leg["assessment"]["metrics"] is None
        return
    assert leg["forecast"]["allow"] and leg["run"]["ticks"]==64
    run=leg["run"]
    assert all(run["trace"][0][k]==v for k,v in report["release"].items())
    assert leg["assessment"]["trace_sha256"]==study.io.digest(run["trace"])
    assert leg["assessment"]["passed"]==(all(run["checks"][k] for k in study.source.base.GATES) and
           run["peak_requested_nm"]<=3.7 and run["stress_pa"]<=92000 and report["identity"]["mass_kg"]<=1.2)
