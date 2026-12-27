import copy
import json
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_upper_wall_relay as study


@pytest.fixture(scope="module")
def evidence():
    path=os.getenv("UPPER_WALL_RELAY_ARCHIVE")
    report=json.loads(Path(path).read_bytes()) if path else study.audit()
    return report,study.io.pinned(study.UPPER)


def test_reproduced_commission_and_fixed_relay(evidence):
    r,doc=evidence
    nominal=study.io.pinned(study.lower.coverage.four.CONTROL)["rows"]["3.60"]["registration"]["body"]
    state=doc["reset"]
    for phase,n in (("movement",64),("hold",16)):
        measured=r["phases"][phase]
        run=measured["run"]
        study.upper.prior.check_run(run,state,n,set())
        state,failed=study.upper.yaw.gated_phase(run,phase,doc["task_protocol"]["caps"],doc["identity"]["mass_kg"])
        assert measured["released"] and measured["failures"]==failed==[]
        assert run["trace_sha256"]==doc["phases"][phase]["run"]["trace_sha256"]
    assert state==r["release"]==doc["release"] and study.io.digest(state)==r["release_sha256"]
    assert r["result"]["start"]["identity"]==doc["identity"]
    assert r["registration"]["body"]["selected_goal_m"]==r["goal_m"]==nominal["selected_goal_m"]
    assert len(r["registration"]["body"]["candidates"])==1
    for k in ("ticks","rates_hz","payload_kg","caps","limits","model_sha256","training_exclusion_sha256","history_sha256"):
        assert r["registration"]["body"][k]==nominal[k]
    run=r["result"]["run"]
    study.upper.prior.check_run(run,state,64,{doc["result"]["run"]["trace_sha256"]})
    assert r["result"]["assessment"]["passed"] and all(run["checks"].values())
    assert run["clipped_commands"]==0 and r["result"]["assessment"]["metrics"]["requested_nm"]==run["peak_requested_nm"]


def test_failed_movement_blocks_hold(monkeypatch,evidence):
    _,doc=evidence
    run=copy.deepcopy(doc["phases"]["movement"]["run"])
    run["peak_requested_nm"]=doc["task_protocol"]["caps"]["requested_torque_nm"]+.01
    calls=[]
    def failed_phase(*args):
        calls.append(1)
        return run
    monkeypatch.setattr(study.cap.previous.commissioning,"phase",failed_phase)
    phases,state=study.commission(None,None,doc,study.io.pinned(study.upper.yaw.source.parent.PREP))
    assert len(calls)==1 and state is None and phases["hold"] is None
    assert "requested_torque_nm" in phases["movement"]["failures"]


def test_refuse_changed_release(evidence):
    r,doc=evidence
    substitute=copy.deepcopy(doc["release"])
    substitute["q_rad"][0]+=.001
    with pytest.raises(ValueError):
        study.lower.validate(r["result"],r["registration"],doc,substitute)
