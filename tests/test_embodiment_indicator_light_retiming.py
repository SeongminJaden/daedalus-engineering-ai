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
        from projects.manipulator import embodiment_indicator_light_retiming
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_indicator_light_retiming


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_LIGHT_TIMING_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_fixed_roster_and_retained_control(study,report):
    previous=study.io.pinned(study.COMPARATOR)
    p=report["receipt"]
    assert study.io.digest(p)==report["receipt_sha256"]
    assert study.io.digest(previous["release"])==p["release_sha256"]
    assert p["action"]==previous["result"]["action"] and p["ik"]==previous["result"]["ik"]
    assert [r["ticks"] for r in p["roster"]]==[32,48,64]
    assert p["roster"][1]["forecast"]==previous["result"]["forecast"]
    assert report["heavier_selected_control"]==previous["control_assessment"]
    eligible=[]
    for r in p["roster"]:
        f=r["forecast"]
        assert [s["time_s"] for s in f["samples"]]==[i/32 for i in range(r["ticks"]+1)]
        margins={}
        for k,cap in (("stress_pa",92000.),("torque_nm",3.70),("displacement_m",5e-7)):
            margins[k]=cap-max(s[k] for s in f["samples"])
        assert margins==f["margins"]
        if all(v>=0 for v in margins.values()):
            eligible.append(r["ticks"])
    assert p["selected_ticks"]==next(iter(eligible),None)


def test_conditional_simulation(study,report):
    p=report["receipt"]
    if p["selected_ticks"] is None:
        assert report["run"] is None and report["assessment"] is None
        return
    run=report["run"]
    assert run["ticks"]==p["selected_ticks"] and study.io.digest(run["trace"])==report["assessment"]["trace_sha256"]
    assert study.io.digest({k:run["trace"][0][k] for k in study.source.base.STATE})==p["release_sha256"]
    assert report["assessment"]["passed"]==(all(run["checks"][k] for k in study.source.base.GATES)
        and run["peak_requested_nm"]<=3.70 and run["stress_pa"]<=92000. and p["identity"]["mass_kg"]<=1.2)
