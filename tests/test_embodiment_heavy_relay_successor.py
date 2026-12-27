import json
import math
import os
from pathlib import Path
import pytest


def test_authorization_tamper_refused():
    from projects.manipulator import embodiment_heavy_relay_successor as study
    doc=study.io.pinned(study.PARENT)
    doc["authorization"]["reinitialize_from"]=doc["protocol"]["target"]
    with pytest.raises(ValueError,match="authorization"):
        study.authorized_state(doc)


def test_achieved_state_drives_fresh_query_execution_and_duty():
    from projects.manipulator import embodiment_heavy_relay_successor as study
    path=os.environ.get("HEAVY_RELAY_ARCHIVE")
    report=json.loads(Path(path).read_bytes()) if path else study.audit()
    p=report["registration"]["body"]
    doc=study.io.pinned(study.PARENT)
    state=study.authorized_state(doc)
    assert p["starts"][0]["release_sha256"]==study.io.digest(state)!=study.io.digest(doc["protocol"]["target"])
    assert p["training_delta_gap_m"]>=.004 and not p["historical_overlap"]
    assert study.io.digest(p)==report["registration"]["sha256"]
    r=report["result"]
    if r["run"] is None:
        assert r["assessment"]["metrics"] is None and report["duty"] is None
        return
    run=r["run"]
    assert all(run["trace"][0][k]==v for k,v in state.items())
    assert run["trace_sha256"]==study.io.digest(run["trace"])!=doc["protocol"]["next_trace"]
    tau=[row["command"]["applied_nm"][1] for row in run["trace"][:-1]]
    assert math.sqrt(sum(t*t for t in tau)/64)==pytest.approx(report["duty"]["task_shoulder_rms_nm"])
    assert report["duty"]["prefix_s"]==8.
