import json
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def study():
    limit = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(limit,3000))
        from projects.manipulator import embodiment_guide_rail_wall_sequence
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_guide_rail_wall_sequence


@pytest.fixture(scope="module")
def report(study):
    path = os.environ.get("GUIDE_RAIL_SEQUENCE_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_source_handoffs_and_gated_outcomes(study,report):
    src = study.io.pinned(study.RELEASE)
    rail = study.io.pinned(study.parent.replay.guide.CONTROL)
    control, = [r for r in rail["trials"] if r["goal_m"]==report["goals_m"][0] and r["ticks"]==32]
    assert len(report["branches"]) == 2 and report["goals_m"] == rail["protocol"]["goals_m"]
    for branch,run in zip(report["branches"],(control["ungated_run"],src["leg"]["run"]),strict=True):
        state = {k:run["trace"][-1][k] for k in study.source.base.STATE}
        assert branch["handoff"] == state and study.io.digest(state)==branch["handoff_sha256"]
        assert branch["first"]["trace_sha256"] == study.io.digest(run["trace"])
        second = branch["second"]
        assert second["assessment"]["goal_m"] == report["goals_m"][1]
        if second["run"]:
            trace = second["run"]["trace"]
            assert all(trace[0][k] == v for k,v in state.items())
            assert second["forecast"]["allow"] and second["training_gap_m"]>=.004
            assert second["assessment"]["trace_sha256"] == study.io.digest(trace)
            assert branch["route_passed"] == second["assessment"]["passed"]
        else:
            assert not branch["route_passed"] and second["assessment"]["metrics"] is None


def test_invalid_predecessor_cannot_release(study):
    src = study.io.pinned(study.RELEASE)["leg"]
    assert study.handoff(None,None) is None
    for key in ("allowed","passed"):
        assert study.handoff(src["run"],dict(src["assessment"],**{key:False})) is None
    with pytest.raises(ValueError,match="trace"):
        study.handoff(src["run"],dict(src["assessment"],trace_sha256="altered"))
