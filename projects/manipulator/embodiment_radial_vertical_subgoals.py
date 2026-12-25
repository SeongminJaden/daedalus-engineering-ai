"""Compose gated radial commands on ideal Cartesian positions along held-out vertical routes."""
import json
import math
from . import embodiment_radial_vertical_preflight as preflight

radial = preflight.radial
PARENT = "938f4d94a270935aabaed4e55a8234f49c0f89697d78926f7c13f77d563f7f4d"
ARCHIVE = radial.ARCHIVE.with_name("embodiment-radial-vertical-subgoals-v1.json")
MAX_STEPS = 12


def partition(distance, support):
    low, high = support
    if not all(math.isfinite(v) for v in (low,high,distance)) or not 0<low<=high or distance<0:
        raise ValueError("Invalid radius or support interval")
    if distance==0:
        return 0
    for n in range(1,MAX_STEPS+1):
        if low<=distance/n<=high:
            return n
    return None


def compose(model, samples):
    position = samples[0]["xyz"]
    rows = []
    active = True
    for start,end in zip(samples,samples[1:]):
        goal = end["xyz"]
        row = dict(start=start,end=end,status="blocked_by_predecessor",steps=[],partition_count=None,
                   direct_decision=None,terminal_command_m=None)
        rows.append(row)
        if not active:
            continue
        row["direct_decision"] = radial.predict(model,position,goal)
        n = partition(math.dist(position,goal),model["support_m"])
        row["partition_count"] = n
        if n is None:
            row["status"]="no_supported_equal_partition_within_budget"
            active=False
            continue
        origin = position
        for j in range(1,n+1):
            target = goal if j==n else [a+(b-a)*(j/n) for a,b in zip(origin,goal,strict=True)]
            decision = radial.predict(model,position,target)
            request = dict(tool_xyz=position,goal_xyz=target)
            row["steps"].append(dict(index=j,reference_time_s=end["t"] if j==n else start["t"]+(end["t"]-start["t"])*j/n,
                                     request=request,request_sha256=radial.bc._digest(request),decision=decision))
            if decision["command_m"] is None:
                row["status"]="abstained_on_subgoal"
                active=False
                break
            position = decision["command_m"]
        if active:
            row["terminal_command_m"]=position
            active=position==goal
            row["status"]=("already_at_goal" if n==0 else "composed_exact_endpoint") if active else "command_endpoint_mismatch"
    return rows


def audit():
    pin=radial.previous.pinned
    parent=pin(preflight.ARCHIVE,PARENT)
    sha=preflight.selection.first.RADIAL_SHA
    frozen=pin(radial.ARCHIVE,sha)
    if (radial.bc._digest(frozen["model"])!=parent["policy_model_sha256"] or
            frozen["model"]["support_m"]!=parent["support_m"] or parent["selected_design"]!="short"):
        raise ValueError("Model or selected design mismatch")
    rows=[]
    for original in parent["rows"]:
        samples=[original["reference_start"],original["entry"],*(s["reference"] for s in original["successors"])]
        segments=compose(frozen["model"],samples)
        if segments[0]["direct_decision"]!=original["decision"] or original["task"]["split"]!="held_out":
            raise ValueError("Direct control or split mismatch")
        rows.append(dict(task=original["task"],segments=segments,tracking_error_m=None,stock=None,beam=None,torque=None))
    return dict(schema="daedalus.radial_vertical_subgoals.v1",sources={radial.ARCHIVE.name:sha,preflight.ARCHIVE.name:PARENT},
                task_sources=parent["sources"],model_sha256=parent["policy_model_sha256"],train_content_sha256=parent["train_content_sha256"],
                design_sha256=parent["selected_design_sha256"],support_m=parent["support_m"],max_steps_per_segment=MAX_STEPS,
                rows=rows,scope="Ideal command propagation; interpolated reference times only")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
