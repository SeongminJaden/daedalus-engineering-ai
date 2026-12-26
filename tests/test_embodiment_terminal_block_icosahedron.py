import json
import os
from pathlib import Path
import sys
import math

import numpy as np
import pytest


@pytest.fixture(scope="module")
def study():
    limit=sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(limit,3000))
        from projects.manipulator import embodiment_terminal_block_icosahedron
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_terminal_block_icosahedron


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("TERMINAL_ICOSA_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_fixed_curriculum_no_evaluation_reads(study,report,monkeypatch):
    monkeypatch.setattr(study.io,"pinned",lambda *args:pytest.fail("fit attempted an archive read"))
    rows,model=study.train(report["model"]["body"]["parent_sha256"])
    assert rows==report["training"] and model==report["model"]
    assert len({tuple(r["delta_m"]) for r in rows})==12
    baseline=dict(status="abstained",command_m=None)
    for r in rows:
        assert math.dist([0,0,0],r["delta_m"])==pytest.approx(.05*math.sqrt(3))
        command=study.infer(model,baseline,r["tool_m"],r["goal_m"])["command_m"]
        assert np.allclose(np.subtract(command,r["tool_m"]),r["label_m"],rtol=0,atol=1e-12)
    assert study.infer(model,baseline,[0,0,0],[.15,0,0])["status"]=="abstained"
    issued=dict(status="issued",command_m=[1,2,3])
    assert study.infer(model,issued,[0]*3,[0]*3) is issued
    with pytest.raises(ValueError,match="Invalid model"):
        study.infer(dict(model,sha256="changed"),baseline,[0]*3,[0]*3)


def test_evaluation_split_and_gate_witnesses(study,report):
    old=study.io.pinned(study.EVALUATION)
    assert len(report["results"])==len(old["results"])==2
    assert report["evaluation_protocol_sha256"]==old["protocol_sha256"]
    for new,control in zip(report["results"],old["results"],strict=True):
        assert control["leg"]["decision"]==new["baseline"]
        assert study.io.digest(control["handoff"])==new["handoff_sha256"]
        assert new["assessment"]["goal_m"]==old["protocol"]["goal_m"]
        if new["adapted"] is not None:
            assert min(new["delta_gap_m"],report["held_goal_gap_m"])>=.004
            assert report["history_goal_gap_m"]>=.020
        if new["run"]:
            run=new["run"]
            caps=old["protocol"]["caps"]
            identity=next(i for i,h in zip(old["protocol"]["identities"],old["protocol"]["handoffs"],strict=True) if h==new["handoff_sha256"])
            expected=(all(run["checks"].get(k) is True for k in study.source.base.GATES)
                      and run["stress_pa"]<=caps["stress_pa"] and run["peak_requested_nm"]<=caps["requested_torque_nm"]
                      and identity["mass_kg"]<=caps["mass_kg"])
            assert new["assessment"]["passed"]==expected
            assert new["forecast"]["allow"]
            assert new["assessment"]["trace_sha256"]==study.io.digest(run["trace"])
            assert all(run["trace"][0][k]==v for k,v in control["handoff"].items())
        else:
            assert new["assessment"]["metrics"] is None and new["assessment"]["passed"] is None
