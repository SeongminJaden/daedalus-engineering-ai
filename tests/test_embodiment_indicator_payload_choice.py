import json
import os
from pathlib import Path
import sys

import pytest


@pytest.fixture(scope="module")
def study():
    limit=sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(limit,3000))
        from projects.manipulator import embodiment_indicator_payload_choice
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_indicator_payload_choice


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_PAYLOAD_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_decision_uses_baseline_only(study,report,monkeypatch):
    control=study.io.pinned(study.CONTROL)
    monkeypatch.setattr(study.io,"pinned",lambda *args:pytest.fail("Selection read another scenario"))
    receipt=study.choose(control)
    assert receipt==report["decision"] and receipt["sha256"]==study.io.digest(receipt["body"])
    eligible=[]
    for row in receipt["body"]["rows"]:
        metrics=control["executions"][row["source_execution"]]["assessment"]["metrics"]
        values=dict(metrics,mass_kg=row["mass_kg"])
        margins=[1-values[k]/v for k,v in receipt["body"]["caps"].items()]
        if row["eligible"]:
            assert row["score"]==pytest.approx(min(margins))
            eligible.append((-min(margins),row["mass_kg"],row["section_mm"]))
    assert receipt["body"]["selected"]==min(eligible)[2]
    for execution in control["executions"].values():
        execution["assessment"]["passed"]=False
    assert study.choose(control)["body"]["selected"] is None


def test_load_forecast_and_actual_gate(study,report):
    control=study.io.pinned(study.CONTROL)
    assert report["payload_kg"]==.150 and len(report["rows"])==2
    for new,old in zip(report["rows"],control["branches"],strict=True):
        m=new["assessment"]
        assert new["handoff_sha256"]==old["handoff_sha256"] and new["action"]==old["modes"]["adapted"]["action"]
        nominal=control["executions"][old["modes"]["adapted"]["execution_key"]]["forecast"]
        assert new["forecast"]["samples"]!=nominal["samples"]
        nominal_cap=control["protocol"]["caps"]
        for key,cap in (("stress_pa",nominal_cap["stress_pa"]),("torque_nm",nominal_cap["requested_torque_nm"])):
            assert new["forecast"]["margins"][key]==pytest.approx(cap-max(r[key] for r in new["forecast"]["samples"]))
        if not new["forecast"]["allow"]:
            assert m["request_status"]=="forecast_withheld" and new["run"] is None and m["passed"] is None and m["metrics"] is None
        else:
            assert new["run"] and m["trace_sha256"]==study.io.digest(new["run"]["trace"])
