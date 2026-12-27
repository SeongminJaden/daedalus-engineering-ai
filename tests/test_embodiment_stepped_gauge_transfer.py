import json
import math
import os
from pathlib import Path
from unittest.mock import Mock

from projects.manipulator import embodiment_stepped_gauge_transfer as study


def test_all_fixed_treads_excluded_before_both_policies(monkeypatch):
    registry=study.relay.socket.previous.registry
    blocked=Mock(side_effect=AssertionError("Excluded fixture reached inference"))
    def guard():
        hist,train,_,*rest=registry()
        return hist,train,blocked,*rest
    monkeypatch.setattr(study.relay.socket.previous,"registry",guard)
    monkeypatch.setattr(study.relay.cap.indicator.previous,"infer",blocked)
    report=study.audit()
    blocked.assert_not_called()
    registration=report["registration"]
    assert registration["sha256"]==study.io.digest(registration["body"])
    body=registration["body"]
    assert body["selected_goal_m"] is None and report["unique_plant_runs"]==0
    assert len(body["candidates"])==5 and len(body["starts"])==len(report["rows"])==2
    for i,c in enumerate(body["candidates"]):
        assert c["goal_m"]==[.455,(224+6*i)/1000,(77-7*i)/1000]
        gap=math.dist(c["goal_m"],c["spacing"]["nearest_historical_m"])
        assert gap==c["spacing"]["historical_gap_m"]<.020 and not c["eligible"]
    for row,ref in zip(report["rows"],(study.grid.lower.YAW,study.grid.YAW),strict=True):
        doc=study.io.pinned(ref)
        assert row["start"]==dict(identity=doc["identity"],release_sha256=study.io.digest(study.relay.cap.verify_release(doc)))
        assert row["executions"]=={}
        assert set(row["policies"])=={"combined","frozen"}
        assert all(x==dict(action=None,status="excluded",execution=None,physical_passed=None) for x in row["policies"].values())


def test_previous_task_and_model_pinned():
    path=os.getenv("STEPPED_GAUGE_ARCHIVE")
    r=json.loads(Path(path).read_bytes()) if path else study.audit()
    old=study.io.pinned(study.EJECTOR)["registration"]["body"]
    p=r["registration"]["body"]
    assert p["sources"][study.EJECTOR[0]]==study.EJECTOR[1]
    assert p["history_sha256"]!=old["history_sha256"]
    assert p["training_exclusion_sha256"]==old["training_exclusion_sha256"]
    assert p["combined_model_sha256"]==old["combined_model_sha256"]
    for c in p["candidates"]:
        assert c["spacing"]["historical_gap_m"]<=min(math.dist(c["goal_m"],t["goal_m"]) for t in old["candidates"])
