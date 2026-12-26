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
        from projects.manipulator import embodiment_coverage_section_choice
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_coverage_section_choice


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("COVERAGE_SECTION_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_full_denominators_and_masses(study,report):
    assert len(report["rows"]) == 12
    assert len({(r["family"],r["index"],r["section"]) for r in report["rows"]}) == 12
    for d in report["decisions"].values():
        required = {tuple(k) for k in d["required"]}
        eligible = []
        for s in study.sections:
            rows = [r for r in report["rows"] if r["section"] == s and (r["family"],r["index"]) in required]
            if len(rows) == len(required) and all(r["allowed"] and r["passed"] and r["trace_sha256"] for r in rows):
                eligible.append(s)
        ordered = sorted(eligible,key=lambda s:report["designs"][s]["identity"]["mass_kg"])
        assert d["feasible"] == ordered and d["selected"] == next(iter(ordered),None)
    assert all(r["status"] == "abstained" and r["passed"] is None and r["metrics"] is None
               for r in report["rows"] if r["family"] == "offset_bore")
    assert report["decisions"]["all_marks"]["selected"] is None


def test_new_clip_traces_and_native_gate(study,report):
    donor = study.io.pinned(study.prior.dev.ASPECT)
    mark_rows = [r for r in report["rows"] if r["section"] == study.sections[1] and r["family"] == "clip_tower"]
    for execution,mark in zip(report["candidate_clip"],mark_rows,strict=True):
        run = execution["run"]
        if run is None:
            assert mark["passed"] is None and mark["trace_sha256"] is None
            continue
        assert study.io.digest(run["trace"]) == mark["trace_sha256"]
        assert all(run["trace"][0][key] == value for key,value in donor["release"].items())
        assert mark["allowed"] == all(v >= 0 for v in execution["corrected"]["margins"].values())
        passed = all(run["checks"].get(k) is True for k in study.source.base.GATES)
        caps = donor["caps"]
        assert mark["passed"] == (passed and run["peak_requested_nm"] <= caps["requested_torque_nm"]
            and run["stress_pa"] <= caps["stress_pa"] and donor["identity"]["mass_kg"] <= caps["mass_kg"])


def test_missing_and_duplicate_marks(study,report):
    first = report["rows"][0]
    key = (first["family"],first["index"])
    missing = study.select([],report["designs"],[key])
    assert missing["selected"] is None
    assert all(c["blockers"][0]["reason"] == "missing_evidence" for c in missing["candidates"].values())
    with pytest.raises(ValueError,match="Duplicate"):
        study.select([first,first],report["designs"],[key])
