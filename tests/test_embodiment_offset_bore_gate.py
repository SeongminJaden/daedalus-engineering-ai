import json
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def study():
    previous = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(previous, 3000))
        from projects.manipulator import embodiment_offset_bore_gate
    finally:
        sys.setrecursionlimit(previous)
    return embodiment_offset_bore_gate


@pytest.fixture(scope="module")
def report(study):
    path = os.environ.get("OFFSET_BORE_REPORT")
    if path:
        return json.loads(Path(path).read_bytes())
    source = Path("docs/physical_ai") / study.EXCLUDED[0]
    return study.audit(source if source.exists() else "/tmp/bushing-plate-gate.json")


def test_selection_by_geometry_only(study, report):
    roster = report["roster"]
    assert len(roster) == 24
    assert len({tuple(r["index"]) for r in roster}) == 24
    assert roster == sorted(roster,key=lambda r:(sum(i*i for i in r["index"]),-r["index"][0],r["index"][1]))
    for r in roster:
        assert r["eligible"] == (all(s["historical_gap_m"] >= .020 and s["train_gap_m"] >= .004 for s in r["spacing"])
            and all(s["gap_m"] >= .004 and not s["overlap"] for s in r["requests"]))
    assert report["protocol"]["goals_m"] == next(r["goals_m"] for r in roster if r["eligible"])
    assert study.io.digest(roster) == report["protocol"]["selection_sha256"]
    assert study.io.digest(report["protocol"]) == report["protocol_sha256"]


def test_fixed_roster_and_counterfactuals(study, report):
    trials = report["trials"]
    assert [(r["section"], r["assessment"]["goal_m"]) for r in trials] == [
        (s,g) for s in study.parent.aspect.SECTIONS for g in report["protocol"]["goals_m"]]
    assert all(sum(c.values()) == 4 for c in report["counts"].values())
    calibrated = study.io.pinned(study.parent.CALIBRATION)
    for row in trials:
        mark, run = row["assessment"], row["ungated_run"]
        if run is None:
            assert mark["passed"] is None and mark["metrics"] is None
            assert set(mark["labels"].values()) == {"unscored"}
            continue
        assert mark["trace_sha256"] == study.io.digest(run["trace"])
        q = {k:run["trace"][0][k] for k in study.source.base.STATE}
        assert study.io.digest(q) == report["protocol"]["designs"][row["section"]]["release_sha256"]
        for section,model in calibrated["models"].items():
            assert mark["predictions"][section] == all(
                v >= model["body"]["offsets"][k] for k,v in row["forecast"]["margins"].items())


def test_tampered_exclusion_refused(study, tmp_path):
    path = tmp_path / "excluded.json"
    path.write_text("{}")
    with pytest.raises(ValueError,match="Changed excluded fixture"):
        study.excluded_input(path)
