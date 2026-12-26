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
        from projects.manipulator import embodiment_indicator_loaded_comparator
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_indicator_loaded_comparator


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_COMPARATOR_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_matched_reset_separate_release(study,report):
    old=study.io.pinned(study.CONTROL)
    keys=study.source.base.STATE
    state={k:old["phases"]["movement"]["run"]["trace"][0][k] for k in keys}
    assert report["identity"]["arm_sha256"]!=old["identity"]["arm_sha256"]
    assert report["task_protocol"]["payload_kg"]==old["payload_kg"]==.150
    assert report["task_protocol"]["goal_m"]==old["target_m"]
    for name in ("movement","hold"):
        phase=report["phases"][name]
        if state is None:
            assert phase is None
            continue
        run=phase["run"]
        assert study.io.digest(run["trace"])==run["trace_sha256"]
        assert all(run["trace"][0][k]==v for k,v in state.items())
        assert [r["reference_q_rad"] for r in run["trace"]]==[r["reference_q_rad"] for r in old["phases"][name]["run"]["trace"][:len(run["trace"])]]
        assert phase["released"]==(not phase["failures"])
        state={k:run["trace"][-1][k] for k in keys} if phase["released"] else None
    assert report["release"]==state
    if state:
        assert study.io.digest(state)!=report["control_release_sha256"]


def test_task_outcome_and_censoring(study,report):
    result=report["result"]
    assert report["retained_choice"]==study.io.pinned(study.CONTROL)["identity"]
    assert report["control_assessment"]["passed"] is True
    if report["release"] is None:
        assert result["status"]=="blocked_commissioning" and result["run"] is None
    elif result["run"] is None:
        assert result["release_sha256"]==study.io.digest(report["release"])
        assert result["assessment"]["passed"] is None and result["assessment"]["metrics"] is None
        if result["status"]=="forecast_withheld":
            assert any(m<0 for m in result["forecast"]["margins"].values())
    else:
        run=result["run"]
        assert run["ticks"]==48 and result["forecast"]["allow"]
        assert all(run["trace"][0][k]==v for k,v in report["release"].items())
        assert result["assessment"]["trace_sha256"]==study.io.digest(run["trace"])
