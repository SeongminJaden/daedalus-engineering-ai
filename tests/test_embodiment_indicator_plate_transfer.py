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
        from projects.manipulator import embodiment_indicator_plate_transfer
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_indicator_plate_transfer


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_PLATE_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_selection_exclusions_and_frozen_models(study,report):
    p=report["protocol"]
    assert study.io.digest(p)==report["protocol_sha256"]
    assert [r["goal_m"] for r in p["roster"]]==[[.448,.174,.091],[.472,.174,.091]]
    eligible=[]
    for r in p["roster"]:
        spatial=r["spacing"]
        ok=spatial["historical_gap_m"]>=.020 and spatial["train_gap_m"]>=.004 and all(
            v["gap_m"]>=.004 and not v["overlap"] for v in r["requests"])
        assert r["eligible"]==ok
        if ok:
            eligible.append(r["goal_m"])
    assert p["goal_m"]==next(iter(eligible),None)
    model=study.io.pinned(study.MODEL)["model"]
    assert p["models"]==[model["body"]["parent_sha256"],study.io.digest(model["body"])]


def test_matched_runs_and_nulls(study,report):
    old=study.io.pinned(study.previous.EVALUATION)
    keys=set()
    assert len(report["branches"])==2
    for idx,(b,o) in enumerate(zip(report["branches"],old["results"],strict=True)):
        assert b["handoff_sha256"]==study.io.digest(o["handoff"])
        if report["protocol"]["goal_m"] is None:
            assert not b["modes"] and b["status"]=="no_eligible_target"
            continue
        assert set(b["modes"])=={"baseline","adapted"}
        for mode in b["modes"].values():
            key=mode["execution_key"]
            if mode["action"]["command_m"] is None:
                assert key is None
            else:
                keys.add(key)
                execution=report["executions"][key]
                run=execution["run"]
                if run:
                    assert execution["forecast"]["allow"] and study.io.digest(run["trace"])==execution["assessment"]["trace_sha256"]
                    assert all(run["trace"][0][k]==v for k,v in o["handoff"].items())
                    caps=report["protocol"]["caps"]
                    assert execution["assessment"]["passed"]==(all(run["checks"].get(k) is True for k in study.source.base.GATES)
                        and run["peak_requested_nm"]<=caps["requested_torque_nm"] and run["stress_pa"]<=caps["stress_pa"]
                        and report["protocol"]["identities"][idx]["mass_kg"]<=caps["mass_kg"])
                else:
                    assert execution["assessment"]["metrics"] is None
    assert keys==set(report["executions"]) and len(keys)<=4
