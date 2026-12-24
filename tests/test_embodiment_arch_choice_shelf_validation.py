import copy
import hashlib
import json

import pytest
from projects.manipulator import embodiment_arch_choice_shelf_validation as study


def test_locked_design_and_registry():
    r=json.loads(study.ARCHIVE.read_bytes())
    choice=json.loads(study.selection.ARCHIVE.read_bytes())
    task=r["task"]
    assert task["family"]=="shelf_lift" and task["split"]=="held_out"
    assert task["xyz_m"]==[[.48,.17,-.04],[.48,.22,-.04],[.51,.24,-.02]]
    assert task["task_id"] not in r["selection_task_ids"] and task["family"] not in r["fitting_families"]
    assert choice["decision"]["selected"]==r["fixed_design"]=="short"
    assert choice["candidates"]["short"]["design_sha256"]==r["result"]["properties"]["design_sha256"]
    assert choice["adapted_sha256"]==r["adapted_sha256"]
    for f,sha in r["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha


def test_registry_refuses_training_overlap_and_split_change():
    record=next(r for r in json.loads(study.shelf.TASK_FILE.read_bytes())["records"] if r["task"]=="shelf_lift")
    choice=json.loads(study.selection.ARCHIVE.read_bytes())
    model=json.loads(study.prior.source.ARCHIVE.read_bytes())["model"]
    train=json.loads((study.prior.source.gate.data/study.prior.source.bc.TRAIN).read_bytes())
    assert study.validate_task(record,train,choice,model)["family"]=="shelf_lift"
    bad=copy.deepcopy(train)
    bad["episodes"][0]["task"]["family"]="shelf_lift"
    with pytest.raises(ValueError):
        study.validate_task(record,bad,choice,model)
    with pytest.raises(ValueError):
        study.validate_task(dict(record,split="development"),train,choice,model)


def test_roster_and_unsupported_or_failed_successors():
    r=json.loads(study.ARCHIVE.read_bytes())
    case=r["result"]
    assert len(case["starts"])==4 and len(case["sites"])==2
    assert case["selected"]==study.transfer.wall.parent.seq.roster.seeds.select(case["starts"])
    if case["motion"]:
        assert case["static_path"]["summary"]["sampled_pass"] and case["motion"]["ticks"]==64
    active=case["released"]
    if active:
        assert all(case["hold"]["checks"].values())
    for i,site in enumerate(case["sites"]):
        assert site["goal_m"]==r["task"]["xyz_m"][i+1] and site["deadline_s"]==3.+i*.5
        if not active:
            assert site["status"]=="blocked" and site["request"] is None and site["run"] is None
        if site["status"]=="abstained":
            assert site["decision"]["command_m"] is None and site["run"] is None
        active=site["status"]=="passed"
    assert case["sequence_pass"]==all(s["status"]=="passed" for s in case["sites"])
