import json
import os
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_guide_rail_gate_test
    return embodiment_guide_rail_gate_test


def test_false_withholding_is_distinct_from_safe_rejection(study):
    assert study.classify(False,True) == "withheld_passed"
    assert study.classify(False,False) == "withheld_failed"
    assert study.classify(True,True) == "allowed_passed"
    assert study.classify(True,False) == "allowed_failed"


def test_registered_clocks_controls_and_measured_labels(study):
    path = os.getenv("GUIDE_RAIL_REPORT")
    d = json.loads(Path(path).read_text()) if path else study.audit()
    assert d["required"] == sum(d["counts"].values()) == 4
    assert d["protocol_sha256"] == study.io.digest(d["protocol"])
    donor = study.io.pinned(study.source.NOMINAL)
    assert d["protocol"]["release_sha256"] == study.io.digest(donor["release"])
    for i,trial in enumerate(d["trials"]):
        assert trial["goal_m"] == d["protocol"]["goals_m"][i//2]
        assert trial["ticks"] == (16,32)[i%2]
        if trial["forecast"] is None:
            assert trial["ungated_pass"] is None and trial["classification"] == "unscored"
            continue
        f,r = trial["forecast"],trial["ungated_run"]
        assert d["goal_spacing"][i//2]["eligible"] and trial["delta_gap_m"] >= .004
        assert len(f["samples"]) == 33
        assert f["samples"][-1]["time_s"] == trial["ticks"]/32
        if i%2:
            fast = d["trials"][i-1]["forecast"]["samples"]
            for j in (0,32):
                np.testing.assert_allclose(f["samples"][j]["torque_nm"],fast[j]["torque_nm"],rtol=0,atol=1e-10)
        assert all(r["trace"][0][k] == v for k,v in donor["release"].items())
        assert study.io.digest(r["trace"]) == r["trace_sha256"]
        torque = max(abs(t) for x in r["trace"] if x["command"] for t in x["command"]["requested_nm"])
        stress = max(x["stress_pa"] for x in r["beam"])
        passed = (all(r["checks"][k] for k in study.source.base.GATES) and torque <= donor["caps"]["requested_torque_nm"]
                  and stress <= donor["caps"]["stress_pa"] and donor["identity"]["mass_kg"] <= donor["caps"]["mass_kg"])
        assert trial["classification"] == study.classify(all(v>=0 for v in f["margins"].values()),passed)
