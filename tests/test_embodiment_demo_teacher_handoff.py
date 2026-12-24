import json
import math

import pytest

from projects.manipulator import embodiment_demo_teacher_handoff as study

ARCHIVE = study.gate.data/"embodiment-demo-teacher-handoff-v1.json"


def test_regeneration_uses_saved_clone_only(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("No new clone commands")
    monkeypatch.setattr(study.gate.adapter,"infer",forbidden)
    actual = study.study()
    assert (json.dumps(actual,sort_keys=True,indent=2,allow_nan=False)+"\n").encode() == ARCHIVE.read_bytes()


def test_own_state_carried_across_all_waypoints():
    data = json.loads(ARCHIVE.read_bytes())
    assert data["split"] == "development" and len(data["cases"])==3
    parent = study.load(study.gate.PARENT,study.gate.PARENT_SHA)
    for c in data["cases"]:
        original, = [r for r in parent["runs"] if r["trace_sha256"] == c["trace_sha256"]]
        rows = c["teacher_rows"]
        assert c["boundary"] == original["rows"][6]
        assert [r["tick"] for r in rows] == list(range(7,28))
        assert rows[0]["q_before_rad"] == c["boundary"]["q_rad"]
        assert all(a["q_rad"]==b["q_before_rad"] for a,b in zip(rows,rows[1:]))
        assert any(r["q_rad"]!=original["rows"][r["tick"]]["q_rad"] for r in rows)
        for r in rows:
            assert r["goal_m"] == original["rows"][r["tick"]]["goal_m"]
            assert math.dist(r["actual_m"],r["goal_m"]) == r["error_m"]


def test_error_integrals_and_movement_budget():
    data = json.loads(ARCHIVE.read_bytes())
    for c in data["cases"]:
        errors = [r["error_m"] for r in [c["boundary"],*c["teacher_rows"]]]
        integral = .05*(sum(errors)-.5*(errors[0]+errors[-1]))
        assert integral == pytest.approx(c["teacher"]["error_integral_m_s"])
        assert c["teacher"]["error_integral_m_s"] < c["clone"]["error_integral_m_s"]
        assert c["teacher"]["speed_clipped_updates"] == c["clone"]["speed_clipped_updates"]
        assert c["teacher_status"] == "completed" and c["common_horizon_s"] == 1.35
