import copy
import json
import hashlib
import math
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_route_equivariant_adapter as study


def test_training_seal_support_and_zero_anchor():
    ico,shell = map(study.io.pinned,(study.lessons.ICO,study.lessons.SHELL))
    model = study.fit(ico,shell)
    base = dict(status="abstained",command_m=None)
    assert model["body"]["count"] == 30
    assert study.infer(model,base,[0,0,0],[0,0,0])["command_m"] == [0,0,0]
    for axis in range(3):
        d = [0.,0.,0.]
        d[axis] = .070
        decision = study.infer(model,base,[0]*3,d)
        assert math.isclose(decision["command_m"][axis],.070*model["body"]["gain"])
        d[axis] = .100
        assert study.infer(model,base,[0]*3,d)["command_m"] is None
    changed = copy.deepcopy(shell)
    changed["training"][0]["label_m"][0] += .001
    with pytest.raises(ValueError,match="training split"):
        study.fit(ico,changed)


def test_recorded_evaluation():
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-route-equivariant-adapter-v1.json"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == "7af55cbe24aa1ec3b8a37244bc789c4f0702c7d29e21a1bc22ecf03841d126bc"
    report = study.audit() if os.environ.get("ROUTE_EQUIVARIANT_REPLAY") == "1" else json.loads(archive.read_text())
    assert report["protocol_sha256"] == study.io.digest(report["protocol"])
    assert report["model"] == study.fit(*map(study.io.pinned,(study.lessons.ICO,study.lessons.SHELL)))
    assert len(report["route"]) == len(report["offline"]) == 2
    prior = study.io.pinned(study.bridge.REVERSE)
    for row,old in zip(report["route"],prior["rows"],strict=True):
        assert row["start"]["release_sha256"] == study.io.digest(old["state"])
        assert row["baseline"]["command_m"] is None
        result = row["adapted"]
        assert result["assessment"]["passed"] is True
        assert result["action"]["branch"] == "anchored_isotropic_fit"
        if result["run"] is not None:
            run = result["run"]
            assert study.io.digest(run["trace"]) == run["trace_sha256"]
            assert all(run["trace"][0][k] == v for k,v in old["state"].items())
            caps = row["registration"]["caps"]
            assert result["assessment"]["passed"] == (all(run["checks"].values())
                and run["peak_requested_nm"] <= caps["requested_torque_nm"] and run["stress_pa"] <= caps["stress_pa"]
                and row["start"]["identity"]["mass_kg"] <= caps["mass_kg"])
        else:
            assert result["assessment"]["passed"] is None
    for row in report["offline"]:
        assert row["physical_passed"] is None
        if row["eligible"]:
            assert min(row["training_delta_gap_m"],row["historical_delta_gap_m"]) >= .004
            adapted = row["methods"]["adapted"]
            if row["depth_mm"] == 70:
                assert adapted["teacher_error_m"] < 1e-12
            else:
                assert adapted["action"]["command_m"] is None
