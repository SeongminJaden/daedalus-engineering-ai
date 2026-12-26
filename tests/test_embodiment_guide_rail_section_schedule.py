import copy
import json
import os
from pathlib import Path
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_guide_rail_section_schedule
    return embodiment_guide_rail_section_schedule


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("GUIDE_RAIL_DESIGN_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_feasibility_before_objective_and_deadline(study):
    goals = [[1,0,0],[2,0,0]]
    opt = dict(id="heavy",section="a",ticks=32,mass_kg=1.1,
               marks=[dict(goal_m=g,allowed=True,passed=True,trace_sha256="trace") for g in goals])
    light = copy.deepcopy(opt)
    light.update(id="light",section="b",mass_kg=1.)
    assert study.choose([opt,light],goals,1.) == "light"
    assert study.choose([opt,light],goals,.5) is None
    light["marks"][0]["allowed"] = False
    assert study.choose([opt,light],goals,1.) == "heavy"
    light["marks"].pop(0)
    assert study.choose([light],goals,1.) is None


def test_matched_controls_and_actual_candidate_gates(study,report):
    ctl = study.io.pinned(study.CONTROL)
    assert len(report["options"]) == 4
    assert len({d["release_sha256"] for d in report["designs"].values()}) == 2
    for opt in report["options"]:
        for i,row in enumerate(opt["marks"]):
            assert row["goal_m"] == report["goals_m"][i]
            j = 2*i + int(opt["ticks"]==32)
            if opt["section"] == "40x80x3.56":
                old = ctl["trials"][j]
                assert row["passed"] == old["ungated_pass"]
                assert row["trace_sha256"] == old["ungated_run"]["trace_sha256"]
                continue
            trial = report["candidate_trials"][j]
            run = trial["run"]
            if run is None:
                assert row["passed"] is None
                continue
            assert all(run["trace"][0][k] == v for k,v in report["candidate_release"].items())
            assert run["trace_sha256"] == study.io.digest(run["trace"]) == row["trace_sha256"]
            assert max(s["stress_pa"] for s in run["beam"]) == row["metrics"]["stress_pa"]
            assert max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"]) == row["metrics"]["requested_nm"]
    for seconds,row in report["decisions"].items():
        limit = float(seconds)
        assert row["joint"] == study.choose(report["options"],report["goals_m"],limit)
