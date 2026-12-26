import itertools
import json
import math
import os
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_cable_comb_calibration
    return embodiment_cable_comb_calibration


def test_training_only_protocol_and_query_guard(study):
    model, rows = study.train("parent_test")
    assert model["body"]["training_sha256"] == study.io.digest(rows)
    assert {tuple(r["delta_m"]) for r in rows} == set(itertools.product((-.05,.05),repeat=3))
    assert all(r["tool_m"] == [.30,.10,.11] for r in rows)
    old = dict(status="abstained",command_m=None)
    assert study.query(model,old,[0,0,0],[.05,0,0])["status"] == "issued"
    assert study.query(model,old,[0,0,0],[.05001,0,0])["status"] == "abstained"
    denied = dict(status="excluded_training",command_m=None)
    assert study.query(model,denied,[0,0,0],[.01,0,0]) == denied
    model["body"]["upper_m"][0] += .01
    with pytest.raises(ValueError,match="Corrupted"):
        study.query(model,old,[0,0,0],[.01,0,0])


def test_no_training_overlap_and_no_imputed_pass(study):
    path = os.getenv("CABLE_COMB_REPORT")
    d = json.loads(Path(path).read_text()) if path else study.audit()
    for trial,s in zip(d["trials"],d["goal_spacing"],strict=True):
        assert trial["goal_m"] == s["goal_m"]
        assert math.dist(s["goal_m"],s["nearest_historical_m"]) == s["historical_gap_m"] >= .020
        assert s["train_gap_m"] >= .004 and trial["training_delta_gap_m"] >= .004
        assert trial["modes"]["baseline"]["execution_key"] is None
    first,second = [t["modes"]["adapted"] for t in d["trials"]]
    assert first["status"] == "failed" and second["status"] == "abstained"
    assert len(d["executions"]) == 1 and second["execution_key"] is None
    e = d["executions"][first["execution_key"]]
    r = e["run"]
    assert r["trace_sha256"] == study.io.digest(r["trace"])
    assert all(r["trace"][0][k] == v for k,v in d["release"].items())
    assert max(x["stress_pa"] for x in r["beam"]) > d["caps"]["stress_pa"]
    assert max(abs(t) for x in r["trace"] if x["command"] for t in x["command"]["requested_nm"]) > d["limits"]["torque_cap_nm"]
    assert r["terminal_error_m"] > d["limits"]["goal_limit_m"] and e["result"]["handoff"] is None
