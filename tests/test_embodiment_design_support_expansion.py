import hashlib
import json

import numpy as np
import pytest
from projects.manipulator import embodiment_design_support_expansion as audit


@pytest.fixture(scope="module")
def report():
    return audit.study()


def test_pinned_results_and_controls(report):
    raw = (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest() == "2a8726885979aa496b86b719d096fca6e5a0add2a398afd40817c2b895809975"
    for design in report["rows"]:
        assert len(design["training_records"]) == 8
        for row in design["tests"]:
            assert row["baseline"] is None and row["baseline_gate"]["clone_response"] is None
        assert [r["adapted"]["scenario_pass"] if r["adapted"] else None for r in design["tests"]] == [True,True,None]
        assert design["tests"][-1]["adapted_gate"]["command_m"] is None


def test_training_only_and_ridge_solution(report,monkeypatch):
    design = report["rows"][0]
    train = json.loads((audit.gate.data/audit.bc.TRAIN).read_bytes())
    cp = json.loads((audit.gate.data/audit.bc.CHECKPOINT).read_bytes())
    extra = design["training_records"]
    monkeypatch.setattr(audit,"TEST_GOALS",[(9.,9.,9.)])
    assert audit.fit(train,cp,extra,design["model"]["design_sha256"]) == design["model"]
    rows = [r for e in train["episodes"] for r in e["samples"]] + extra
    x = np.array([np.subtract(r["goal_xyz"],r["tool_xyz"]) for r in rows])
    w = np.array(design["model"]["weights"])
    y = np.array([r["action_m"] for r in rows])
    np.testing.assert_allclose(x.T@(y-x@w),audit.bc.RIDGE*(w-cp["weights"]),atol=1e-13)
    with pytest.raises(ValueError,match="roster"):
        audit.fit(train,cp,[dict(extra[0],split="held_out"),*extra[1:]],design["model"]["design_sha256"])


def test_design_and_observation_binding(report):
    short, nominal, _ = report["rows"]
    with pytest.raises(ValueError,match="design mismatch"):
        audit.issue(short["model"],nominal["tests"][0]["request"],nominal["model"]["design_sha256"])
    for design in (short,nominal):
        assert {tuple(r["goal_xyz"]) for r in design["training_records"]}.isdisjoint(audit.TEST_GOALS)
        assert all(r["request"]["tool_xyz"]==design["training_records"][0]["tool_xyz"] for r in design["tests"])
