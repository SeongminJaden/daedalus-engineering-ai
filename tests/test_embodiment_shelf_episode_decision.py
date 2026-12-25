import copy
import json
import pytest
from projects.manipulator import embodiment_shelf_episode_decision as study


def test_complete_receipt_no_eligible_option():
    r=study.audit()
    assert study.receipt.encode(r)+b"\n"==study.ARCHIVE.read_bytes()
    assert r["selected_episode_id"] is None and not r["eligible_episode_ids"] and not r["frontier_episode_ids"]
    assert [s["observed_metrics"]["observed_through_s"] for s in r["candidates"]]==[3.75,2.,4.125]
    assert [s["all_phases_observed"] for s in r["candidates"]]==[True,False,False]
    assert all(c["successful_route_objectives"] is None for c in r["candidates"])
    assert [[p["status"] for p in c["phases"]] for c in r["candidates"]]==[
        ["passed"]*4+["failed"],["failed"]+["blocked"]*4,["passed","passed","failed","blocked","blocked"]]
    assert r["pairs"][0]["same_protocol"] and not r["pairs"][0]["same_selected_seed"]
    assert r["pairs"][-1]["same_selected_seed"] and not r["pairs"][-1]["same_protocol"]


def test_reject_passing_flag_and_imputed_stage(tmp_path):
    doc=json.loads(study.receipt.ARCHIVE.read_bytes())
    fake=copy.deepcopy(doc)
    fake["episodes"][0]["sequence_pass"]=True
    with pytest.raises(ValueError):
        study.decision(fake)
    fake=copy.deepcopy(doc)
    fake["episodes"][1]["stages"][1]=doc["episodes"][0]["stages"][1]
    path=tmp_path/"tampered.json"
    path.write_bytes(study.receipt.encode(fake))
    with pytest.raises(ValueError,match="receipt"):
        study.audit(path)
    with pytest.raises(ValueError):
        study.decision(fake)
