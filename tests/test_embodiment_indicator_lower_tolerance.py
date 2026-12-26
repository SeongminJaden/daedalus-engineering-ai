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
        from projects.manipulator import embodiment_indicator_lower_tolerance
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_indicator_lower_tolerance


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_TOLERANCE_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_wall_mass_and_release_chain(study,report):
    control=study.io.pinned(study.CONTROL)
    assert report["section_mm"]==[40,80,3.59]
    assert report["identity"]["arm_sha256"]!=control["identity"]["arm_sha256"]
    beam=report["properties"]["beam"]
    t=.00359
    expected=2700*beam["length_m"]*(.04*.08-(.04-2*t)*(.08-2*t))
    assert expected==pytest.approx(beam["mass_kg"])
    assert report["identity"]["mass_kg"]==pytest.approx(.85+expected)
    keys=study.source.base.STATE
    state={k:control["phases"]["movement"]["run"]["trace"][0][k] for k in keys}
    for name in ("movement","hold"):
        phase=report["phases"][name]
        if state is None:
            assert phase is None
            continue
        r=phase["run"]
        assert study.io.digest(r["trace"])==r["trace_sha256"]
        assert all(r["trace"][0][k]==v for k,v in state.items())
        assert [v["reference_q_rad"] for v in r["trace"]]==[v["reference_q_rad"] for v in control["phases"][name]["run"]["trace"][:len(r["trace"])]]
        assert phase["released"]==(not phase["failures"])
        state={k:r["trace"][-1][k] for k in keys} if phase["released"] else None
    assert report["release"]==state and (not state or state!=control["release"])


def test_one_schedule_and_nullable_outcome(study,report):
    control=study.io.pinned(study.CONTROL)
    assert report["retained_choice"]==control["retained_choice"]
    assert report["task_ticks"]==control["task_ticks"]==64
    assert all(report["task_protocol"][k]==v for k,v in control["task_protocol"].items() if k!="identity")
    leg=report["result"]
    if not report["release"]:
        assert leg["status"]=="blocked_commissioning" and leg["run"] is None
        return
    assert leg["release_sha256"]==study.io.digest(report["release"])
    if leg["forecast"]:
        f=leg["forecast"]
        assert len(f["samples"])==65
        assert f["margins"]["stress_pa"]==pytest.approx(92000-max(x["stress_pa"] for x in f["samples"]))
    if leg["run"] is None:
        assert leg["assessment"]["passed"] is None and leg["assessment"]["metrics"] is None
        return
    r=leg["run"]
    assert leg["forecast"]["allow"] and r["ticks"]==64 and study.io.digest(r["trace"])==leg["assessment"]["trace_sha256"]
    assert all(r["trace"][0][k]==v for k,v in report["release"].items())
    assert leg["assessment"]["passed"]==(all(r["checks"][k] for k in study.source.base.GATES) and r["stress_pa"]<=92000
                                        and r["peak_requested_nm"]<=3.7 and report["identity"]["mass_kg"]<=1.2)
