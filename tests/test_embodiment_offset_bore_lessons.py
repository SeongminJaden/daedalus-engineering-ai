import json
import os
from pathlib import Path
import sys

import numpy as np
import pytest


@pytest.fixture(scope="module")
def study():
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(previous,3000))
        from projects.manipulator import embodiment_offset_bore_lessons
    finally:
        sys.setrecursionlimit(previous)
    return embodiment_offset_bore_lessons


@pytest.fixture(scope="module")
def report(study):
    path = os.environ.get("OFFSET_BORE_LESSONS_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_train_without_evaluation_and_bounds(study,report,monkeypatch):
    def refuse(*args):
        pytest.fail("Training accessed an archive")
    monkeypatch.setattr(study.io,"pinned",refuse)
    lessons,model = study.train(report["model"]["body"]["parent_sha256"])
    assert lessons == report["training"] and model == report["model"]
    assert len(lessons) == 24
    assert [sum(r["axis"] == a for r in lessons) for a in range(3)] == [8]*3
    baseline = dict(status="abstained",command_m=None)
    for r in lessons:
        action = study.query(model,baseline,r["tool_m"],r["goal_m"])
        assert np.allclose(np.subtract(action["command_m"],r["tool_m"]),r["label_m"],rtol=0,atol=1e-12)
    # Interpolated 60 mm axial request exceeds the original cube half-width.
    assert study.query(model,baseline,[0,0,0],[.060,0,0])["status"] == "issued"
    assert study.query(model,baseline,[0,0,0],[.2,0,0])["command_m"] is None
    issued = dict(status="issued",command_m=[1,2,3])
    assert study.query(model,issued,[0,0,0],[.2,0,0]) is issued
    with pytest.raises(ValueError,match="Changed model"):
        study.query(dict(model,sha256="invalid"),baseline,[0]*3,[0]*3)


def test_evaluation_lineage_and_actual_outcomes(study,report):
    control = study.io.pinned(study.EVALUATION)
    assert len(report["trials"]) == len(control["trials"]) == 4
    for r,b in zip(report["trials"],control["trials"],strict=True):
        mark,run = r["assessment"],r["ungated_run"]
        assert (r["section"],r["goal_m"],r["baseline"]) == (b["section"],b["assessment"]["goal_m"],b["decision"])
        assert min(r["training_gaps_m"].values()) >= .004
        if run is None:
            assert mark["passed"] is None and mark["trace_sha256"] is None
            continue
        assert r["adapted"]["status"] == "issued"
        assert study.io.digest(run["trace"]) == mark["trace_sha256"]
        state = {k:run["trace"][0][k] for k in study.source.base.STATE}
        assert study.io.digest(state) == report["protocol"]["designs"][r["section"]]["release_sha256"]
        caps = report["protocol"]["caps"]
        assert mark["passed"] == (all(run["checks"][k] for k in study.source.base.GATES)
            and run["stress_pa"] <= caps["stress_pa"] and run["peak_requested_nm"] <= caps["requested_torque_nm"]
            and report["protocol"]["designs"][r["section"]]["identity"]["mass_kg"] <= caps["mass_kg"])
