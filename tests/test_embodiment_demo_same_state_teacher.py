import json
import math

import pytest
from projects.manipulator import embodiment_demo_same_state_teacher as study

ARCHIVE = study.gate.data/"embodiment-demo-same-state-teacher-v1.json"


def test_exact_regeneration_without_inference(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Saved clone commands only")
    monkeypatch.setattr(study.gate.adapter,"infer",forbidden)
    data = study.study()
    assert (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode() == ARCHIVE.read_bytes()


def test_interventions_restart_from_original_state_and_match_archived_action():
    data = json.loads(ARCHIVE.read_bytes())
    controls = json.loads((study.gate.data/study.gate.PARENT).read_bytes())
    assert {(r["tick"],r["change_m"]) for r in data["rows"]} == {
        (t,c) for t in (7,16,27) for c in (-.02,0.,.02)}
    for r in data["rows"]:
        run, = [s for s in controls["runs"] if s["trace_sha256"] == r["trace_sha256"]]
        old = run["rows"][r["tick"]]
        assert r["q_before_rad"] == old["q_before_rad"] and r["clone"]["q_rad"] == old["q_rad"]
        assert r["source_row_sha256"] == study.sim._digest(old)
        assert r["outside_hull"]
        assert all(abs(a-b)<=.05+1e-12 for a,b in zip(r["teacher"]["q_rad"],r["q_before_rad"],strict=True))


def test_goal_errors_and_unchanged_verdicts():
    data = json.loads(ARCHIVE.read_bytes())
    assert data["split"] == "development"
    assert sum(r["teacher"]["goal_pass"] for r in data["rows"]) == 4
    for r in data["rows"]:
        assert r["teacher"]["goal_pass"] == r["clone"]["goal_pass"]
        assert math.dist(r["teacher"]["actual_m"],r["goal_m"]) == r["teacher"]["error_m"]
    deltas = [r["teacher_minus_clone_error_m"]*1000 for r in data["rows"]]
    assert min(deltas) < -.07 and 0 < max(deltas) < .003
