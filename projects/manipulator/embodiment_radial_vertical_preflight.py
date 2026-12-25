"""Evaluate the frozen radial policy on registered held-out vertical-approach entry requests."""
import json
import math
from . import embodiment_radial_two_origin_choice as selection
from . import embodiment_tasks as tasks

radial = selection.pair.radial
SELECTION = "0102e6dc610801c688830835b738fce769497bb07b52a2157b587ddeb6e65839"
MANIFEST = "14bc4722ba775f8c3e2f915096b74b2391e27daa848ecd6ecfee080dc6e39211"
FILES = {"vertical_approach-01":"230c82801925eda892bc900a3e990f2d51eb3ea140b0e758075cd0f2de1922dd",
         "vertical_approach-02":"645f7923183c33863bb3f128fa5c5a9352304e27e8b9d688a473ee652bd88ea4"}
ARCHIVE = radial.ARCHIVE.with_name("embodiment-radial-vertical-preflight-v1.json")


def radius_bounds(radius, error, support):
    if not 0 <= error or not all(math.isfinite(x) for x in (radius,error,*support)) or not 0 <= support[0] <= support[1] or radius<0:
        raise ValueError("Invalid uncertainty or support")
    low, high = max(0.,radius-error), radius+error
    return dict(min_radius_m=low,max_radius_m=high,outside_for_all_starts=low>support[1] or high<support[0],
                minimum_interval_gap_m=max(0.,low-support[1],support[0]-high))


def audit():
    pin = radial.previous.pinned
    design = pin(selection.ARCHIVE,SELECTION)
    frozen = pin(radial.ARCHIVE,selection.first.RADIAL_SHA)
    model = frozen["model"]
    chosen = design["decision"]["selected"]
    if (chosen!="short" or not design["candidates"][chosen]["eligible"] or
            design["model_sha256"]!=radial.bc._digest(model) or frozen["model_sha256"]!=design["model_sha256"]):
        raise ValueError("Changed selection or frozen model")
    pin(tasks.MANIFEST,MANIFEST)
    records = [r for r in tasks.audit()["tasks"] if r["family"]=="vertical_approach"]
    if ({r["demo_id"] for r in records}!=set(FILES) or
            "vertical_approach" in {r["family"] for r in model["training_rows"]+design["task_groups"]}):
        raise ValueError("Family roster or split overlap")
    rows = []
    sources = {selection.ARCHIVE.name:SELECTION,radial.ARCHIVE.name:selection.first.RADIAL_SHA,
               "embodiment-tasks-v1/manifest.json":MANIFEST}
    bound = design["limits"]["goal_limit_m"]
    for item in records:
        key = item["demo_id"]
        path = tasks.MANIFEST.with_name(key+".json")
        doc = pin(path,FILES[key])
        if (item["split"]!="held_out" or doc["split"]!=item["split"] or doc["content_sha256"]!=item["content_sha256"]
                or "static_evaluation" not in doc["permitted_use"] or doc["frame"]!="arm_base"
                or doc["units"]!={"position":"m","time":"s"}):
            raise ValueError("Permission, split, or frame mismatch")
        sources["embodiment-tasks-v1/"+path.name] = FILES[key]
        start, entry, *suffix = doc["samples"]
        decision = radial.predict(model,start["xyz"],entry["xyz"])
        rows.append(dict(task=item,reference_start=start,entry=entry,decision=decision,
                         assumed_start_ball=radius_bounds(math.dist(start["xyz"],entry["xyz"]),bound,model["support_m"]),
                         successors=[dict(reference=s,status="blocked_on_abstention" if decision["command_m"] is None
                                          else "unassessed_without_execution",decision=None) for s in suffix],
                         achieved_handoff=None,tracking_error_m=None,torque_nm=None,beam=None,stock=None))
    return dict(schema="daedalus.radial_vertical_preflight.v1",sources=sources,policy_model_sha256=frozen["model_sha256"],
                train_content_sha256=model["train_content_sha256"],training_families=sorted({r["family"] for r in model["training_rows"]}),
                selected_design_sha256=design["candidates"][chosen]["design_sha256"],selected_design=chosen,
                support_m=model["support_m"],illustrative_start_ball_radius_m=bound,rows=rows,
                scope="Two translated placements of one held-out synthetic template; ideal reference-start queries")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
