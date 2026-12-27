import copy
import json
import os
from pathlib import Path

import pytest
from projects.manipulator import embodiment_matched_clock_transfer as study


@pytest.fixture(scope="module")
def report():
    path=os.environ.get("MATCHED_CLOCK_ARCHIVE")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_matched_execution_own_release_and_sealed_choices(report,monkeypatch):
    trial=report["trial"]
    heavy=study.io.pinned(study.cap.previous.CONTROL)
    state=study.cap.verify_release(heavy)
    run=trial["result"]["run"]
    assert heavy["task"]["run"]["ticks"]==48 and run["ticks"]==64
    assert all(run["trace"][0][k]==v for k,v in state.items())
    assert trial["result"]["action"]==heavy["task"]["action"] and trial["result"]["ik"]==heavy["task"]["ik"]
    assert all(run["checks"].values()) and study.io.digest(run["trace"])==trial["result"]["assessment"]["trace_sha256"]
    events=[]
    read,seal=study.split.io.read,study.split.seal
    def record_read(root,ref):
        events.append(ref[0])
        return read(root,ref)
    def record_seal(dev,caps):
        events.append("seal")
        return seal(dev,caps)
    monkeypatch.setattr(study.split.io,"read",record_read)
    monkeypatch.setattr(study.split,"seal",record_seal)
    comparison=study.compare(trial)
    assert study.io.digest(comparison)==study.io.digest(report["comparison"])
    assert events[:5]==[study.split.io.DATA[0],"seal","seal","seal",study.split.stations.RESET[0]]
    scores=comparison["evaluations"]
    assert {k:(v["frozen_selection"],v["frozen_status"]) for k,v in scores.items()}=={
        "registered":("3.60","eligible"),"stress_torque_reserve":("3.66","ineligible"),
        "incompatible_reserves":(None,"abstained")}
    for score in scores.values():
        assert score["full_batch_duty"] is None
        assert all(row["development_ticks"]==row["evaluation_ticks"]==64 for row in score["scored"].values())


@pytest.mark.parametrize("field",["release","metrics","trace"])
def test_reject_changed_evidence(report,field):
    trial=copy.deepcopy(report["trial"])
    if field=="release":
        trial["result"]["release_sha256"]="wrong"
    elif field=="metrics":
        trial["result"]["assessment"]["metrics"]["stress_pa"]=0
    else:
        trial["result"]["run"]["trace"][-1]["q_rad"][0]+=0.001
    with pytest.raises(ValueError):
        study.compare(trial)
