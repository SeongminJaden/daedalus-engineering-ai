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
        from projects.manipulator import embodiment_guide_rail_wall_replay
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_guide_rail_wall_replay


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("GUIDE_RAIL_WALL_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_control_and_common_reference(study,report):
    old = study.io.pinned(study.guide.CONTROL)
    control, = [r for r in old["trials"] if r["ticks"] == 32 and r["goal_m"] == old["protocol"]["goals_m"][0]]
    assert report["rows"][0]["run"] == control["ungated_run"]
    assert len({r["properties"]["design_sha256"] for r in report["rows"]}) == 3
    assert len({r["run"]["trace_sha256"] for r in report["rows"]}) == 3
    for r in report["rows"]:
        run = r["run"]
        assert study.io.digest(run["trace"]) == run["trace_sha256"]
        assert r["independently_commissioned"] == (r["offset_mm"]==0)
        assert all(run["trace"][0][k]==v for k,v in report["protocol"]["release"].items())
        assert [v["reference_q_rad"] for v in run["trace"]] == [
            v["reference_q_rad"] for v in control["ungated_run"]["trace"][:len(run["trace"])]]


def test_changed_section_load_witnesses(study,report):
    for r in report["rows"]:
        run = r["run"]
        b,h,t = (v/1000 for v in r["section_mm"])
        beam = r["properties"]["beam"]
        expected_mass = 2700*beam["length_m"]*(b*h-(b-2*t)*(h-2*t))
        assert expected_mass == pytest.approx(beam["mass_kg"])
        assert run["stress_pa"] == max(v["stress_pa"] for v in run["beam"])
        assert run["peak_requested_nm"] == max(abs(x) for v in run["trace"] if v["command"] for x in v["command"]["requested_nm"])
        assert run["stress_pa"]-r["fixed_wrench_interval_pa"][1] == r["actual_minus_upper_pa"]
        caps = report["protocol"]["caps"]
        assert r["passed"] == (all(run["checks"][k] for k in study.source.base.GATES)
            and run["stress_pa"]<=caps["stress_pa"] and run["peak_requested_nm"]<=caps["requested_torque_nm"] and r["mass_kg"]<=caps["mass_kg"])
