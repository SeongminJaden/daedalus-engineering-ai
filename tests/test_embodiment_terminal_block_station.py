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
        from projects.manipulator import embodiment_terminal_block_station
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_terminal_block_station


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("TERMINAL_BLOCK_STATION_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_registered_first_eligible_and_seal(study,report):
    p=report["protocol"]
    assert study.io.digest(p)==report["protocol_sha256"]
    assert [r["goal_m"] for r in p["roster"]]==[[.464,y,.085] for y in (.240,.265,.290)]
    chosen=None
    for r in p["roster"]:
        s=r["spacing"]
        eligible=(len(r["requests"])==2 and s["historical_gap_m"]>=.020 and s["train_gap_m"]>=.004 and
                  all(not v["history_overlap"] and v["delta_training_gap_m"]>=.004 for v in r["requests"]))
        assert eligible==r["eligible"]
        if eligible and chosen is None:
            chosen=r["goal_m"]
    assert chosen==p["goal_m"]
    bank=[[(0.,0.,0.)],[(0.,0.,0.)]]
    train=[dict(goal_m=[0.,0.,0.],delta_m=[0.,0.,0.])]
    assert study.select(bank,train,[])[1] is None


def test_own_state_and_no_fallback(study,report):
    parent=study.io.pinned(study.SEQUENCE)
    assert len(report["results"])==len(parent["branches"])==2
    for b,r in zip(parent["branches"],report["results"],strict=True):
        old=b["second"]["run"]["trace"][-1]
        assert r["handoff"]=={k:old[k] for k in study.source.base.STATE}
        if report["protocol"]["goal_m"] is None:
            assert r["leg"] is None
            continue
        leg=r["leg"]
        assert leg["assessment"]["goal_m"]==report["protocol"]["goal_m"]
        if leg["run"]:
            assert leg["forecast"]["allow"] and leg["decision"]["status"]=="issued"
            assert study.io.digest(leg["run"]["trace"])==leg["assessment"]["trace_sha256"]
            assert all(leg["run"]["trace"][0][k]==v for k,v in r["handoff"].items())
        else:
            assert leg["assessment"]["passed"] is None and leg["assessment"]["metrics"] is None
