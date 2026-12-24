"""Fixed selected arch design on the three registered shelf_lift points: prepare, then two requests."""
import json
from . import embodiment_arch_two_origin_choice as selection
from . import embodiment_site_fold_shelf_transfer as shelf

SHA = "30dce799fed1de5d9e74249c75a9c3b932365d3568cc41fb6c8cf13f18affb33"
ARCHIVE = selection.ARCHIVE.with_name("embodiment-arch-choice-shelf-validation-v1.json")
transfer = selection.transfer
prior = transfer.prior


def validate_task(record,train,choice,model):
    name,split,points=record["task"],record["split"],record["target_base_m"]
    families=sorted({e["task"]["family"] for e in train["episodes"]})
    if (name!="shelf_lift" or split!="held_out" or len(points)!=3 or name in families
        or families!=model["training_families"] or train["content_sha256"]!=model["train_sha256"]
        or any(e["task"]["split"]!="train" for e in train["episodes"])
        or any(t["family"]==name or t["task_id"]==record["task_id"] for t in choice["task_groups"])
        or prior.source.bc._digest([name,split,points])!=record["task_id"]):
        raise ValueError("Invalid validation split, task or training lineage")
    return dict(task_id=record["task_id"],family=name,split=split,xyz_m=points)


def audit():
    pin=prior.source.pinned
    choice=pin(selection.ARCHIVE,SHA)
    registry=pin(shelf.TASK_FILE,shelf.TASK_SHA)
    model=pin(prior.source.ARCHIVE,prior.SHA)["model"]
    train_path=prior.source.gate.data/prior.source.bc.TRAIN
    train=pin(train_path,model["train_file_sha256"])
    prior.source.bc.verify(train)
    record,=[r for r in registry["records"] if r["task"]=="shelf_lift" and r["forearm_delta_m"]==-.02]
    task=validate_task(record,train,choice,model)
    morph=pin(transfer.wall.parent.ARCHIVE,transfer.wall.straight.SHA)
    commissioned=transfer.settled.prep.task.rest
    rest=pin(commissioned.ARCHIVE,transfer.settled.prep.task.SHA)
    base=prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02)
    arm=transfer.wall.section_arm(base,(40,80,3.5))
    name=choice["decision"]["selected"]
    if (name!="short" or choice["adapted_sha256"]!=prior.source.bc._digest(model)
        or record["design_sha256"]!=prior.source.bc._digest(base.model_dump(mode="json"))
        or choice["candidates"][name]["design_sha256"]!=transfer.wall.properties(arm)["design_sha256"]
        or rest["cases"][name]["selected"]!="40x80x3.5/folded"):
        raise ValueError("Frozen design/policy choice or seed mismatch")
    fold=rest["cases"][name]["options"]["40x80x3.5/folded"]["start_rad"]
    result=transfer.evaluate(arm,task,morph["cases"][name]["starts"],fold,model,choice)
    return dict(schema="daedalus.arch_choice_shelf_validation.v1",task=task,source_record_id=record["record_id"],
                donor_design_sha256=record["design_sha256"],fixed_design=name,folded_start_rad=fold,
                fitting_families=model["training_families"],selection_task_ids=[t["task_id"] for t in choice["task_groups"]],
                sources={selection.ARCHIVE.name:SHA,shelf.TASK_FILE.name:shelf.TASK_SHA,
                         prior.source.ARCHIVE.name:prior.SHA,train_path.name:model["train_file_sha256"],
                         transfer.wall.parent.ARCHIVE.name:transfer.wall.straight.SHA,commissioned.ARCHIVE.name:transfer.settled.prep.task.SHA},
                result=result,**{k:choice[k] for k in ("limits","adapted_sha256","payload_kg","control_hz","plant_hz","kp","kd",
                                                     "joint_endpoint_limit_rad","terminal_speed_limit_rad_s")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
