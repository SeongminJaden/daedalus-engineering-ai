"""Inventory fixed-design frozen radial evidence by task and execution protocol."""
import hashlib
import json

from . import embodiment_radial_vertical_wall_route_choice as choice

PINS = {
    "radial-two-origin-choice":"0102e6dc610801c688830835b738fce769497bb07b52a2157b587ddeb6e65839",
    "radial-gain-transfer":"789a3ae53e190b01ef31a5f321015b77e3c33a60b2fdf92058781e3756f37973",
    "arch-choice-shelf-validation":"7c5c88ac5694c61749a59bf2148084856405df9d31cbc1cd88463879ef58fbad",
    "radial-vertical-preflight":"938f4d94a270935aabaed4e55a8234f49c0f89697d78926f7c13f77d563f7f4d",
    "radial-vertical-sixth-leg":"db3abad3530f0696cae8fa65474f854b66068058363ff90de8206aa6f0a217ad",
}
DESIGN = "0b409af7814e68f59c7ec9cba13fd8511a9a9c97236ec4a7d385c691c938ff09"
MODEL = "09594b7efab7debd5130ffd92bbae1e10855768943b6ba860f753baac1911887"


def summarize(docs, route):
    arch,fit,shelf,pre,first = (docs[k] for k in PINS)
    fixed = arch["candidates"]["short"]
    designs = [fixed["design_sha256"],shelf["result"]["properties"]["design_sha256"],pre["selected_design_sha256"],
               first["design_sha256"],route["designs"]["3.5"]]
    models = [arch["model_sha256"],fit["model_sha256"],choice.digest(fit["model"]),pre["policy_model_sha256"],
              first["model_sha256"],route["model_sha256"]]
    if any(x!=DESIGN for x in designs) or any(x!=MODEL for x in models) or route["designs"]["4.0"]==DESIGN:
        raise ValueError("Fixed design or frozen model identity mismatch")
    train = fit["model"]["training_rows"]
    training = {r["family"] for r in train}
    if set(pre["training_families"])!=training or pre["train_content_sha256"]!=fit["model"]["train_content_sha256"]:
        raise ValueError("Training lineage mismatch")
    rows = []
    def record(task, protocol, policy, success, feasible, source, **extra):
        task_id = task.get("task_id") or task["demo_id"]
        if task["split"]!="held_out" or task["family"] in training or any(r["task_id"]==task_id for r in train):
            raise ValueError("Evaluation/training split overlap")
        rows.append(dict(task=task,task_id=task_id,protocol=protocol,policy=policy,task_success=success,
                         sampled_gate_pass=feasible,evidence=source,**extra))
    for task,case in zip(arch["task_groups"],fixed["origins"],strict=True):
        if task["task_id"]!=case["task_id"] or case["sites"]!=[dict(observed=True,site=i,status="passed") for i in (1,2,3)] or not case["eligible"]:
            raise ValueError("Inconsistent arch execution")
        record(task,"registered_goals_settled_start","issued",True,True,"radial-two-origin-choice",passed_sites=3)
    saved, = [r for r in fit["rows"] if r["family"]=="shelf_lift"]
    req = shelf["result"]["sites"][0]["request"]
    if (saved["request_sha256"]!=choice.digest(req) or saved["task_id"]!=shelf["task"]["task_id"]
            or saved["tool_m"]!=req["tool_xyz"] or saved["goal_m"]!=req["goal_xyz"]
            or saved["radial_policy"]["status"]!="abstained_outside_radial_support"
            or saved["radial_policy"]["command_m"] is not None or saved["teacher_command"] is not None):
        raise ValueError("Shelf policy request linkage mismatch")
    record(shelf["task"],"registered_entry_settled_start","abstained",None,None,"radial-gain-transfer",
           signed_support_distance_m=saved["radial_policy"]["signed_radial_distance_m"],request_sha256=saved["request_sha256"])
    for row in pre["rows"]:
        task = row["task"]
        if row["decision"]["status"]!="abstained_outside_radial_support" or row["decision"]["command_m"] is not None or row["tracking_error_m"] is not None:
            raise ValueError("Unexpected ideal-entry action or tracking")
        record(task,"registered_entry_ideal_reference_start","abstained",None,None,"radial-vertical-preflight",
               signed_support_distance_m=row["decision"]["signed_radial_distance_m"])
        if task==first["task"]:
            if not first["final_waypoint_passed"] or first["result"]["status"]!="passed" or not all(first["result"]["run"]["checks"].values()):
                raise ValueError("Missing placement 01 execution")
            record(task,"six_subgoals_prescribed_start","issued",True,True,"radial-vertical-sixth-leg",
                   final_trace_sha256=first["result"]["run"]["trace_sha256"],completion_s=first["deadline_s"])
        elif task==route["task"]:
            legs = route["candidates"]["3.5"]["rows"]
            statuses = [s["status"] for s in legs]
            if statuses != ["passed","passed","failed","blocked","blocked","blocked"]:
                raise ValueError("Placement 02 outcome mismatch")
            record(task,"six_subgoals_prescribed_start","issued_until_stop",False,False,"verified_3.5mm_route",
                   site_status=statuses,failed_gates=[k for k,v in legs[2]["checks"].items() if not v],completion_s=None)
        else:
            raise ValueError("Unexpected vertical placement")
    keys = {(r["task_id"],r["protocol"]) for r in rows}
    if len(keys)!=7 or len(rows)!=7 or len({r["task_id"] for r in rows})!=5:
        raise ValueError("Duplicate or missing required evidence")
    return dict(schema="daedalus.radial_cross_task_coverage.v1", design_sha256=DESIGN,model_sha256=MODEL,
                sources=PINS,route_sources=route["sources"],training_families=sorted(training),
                train_content_sha256=fit["model"]["train_content_sha256"],rows=rows,
                excluded_completed_wall_design_sha256=route["designs"]["4.0"],
                scope="Five reused held-out task identities, distinct initializations and protocols; no pooled rate")


def audit():
    sources = {}
    for name,sha in PINS.items():
        raw = choice.entry.SOURCE.with_name(f"embodiment-{name}-v1.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError("Source archive hash mismatch")
        sources[name] = json.loads(raw)
    return summarize(sources,choice.audit())


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
