"""Sequential frozen-clone IK for independent interior edits to four arch translations."""
import json
import numpy as np
from . import embodiment_cartesian_arch_payload as parent

family = parent.family
SOURCE = parent.SOURCE
# Base-frame millimetres. Keep both endpoints and the seed fixed in all cases.
EDITS = {
    "rigid_control": {},
    "raise_first": {1: (0, 10, 0)},
    "offset_second": {2: (0, 0, -10)},
    "both": {1: (0, 10, 0), 2: (0, 0, -10)},
    "unreachable_control": {2: (1000, 0, 0)},
}


def targets(original, edits):
    result = [list(point) for point in original]
    for k, step in edits.items():
        if k <= 0 or k >= len(result)-1:
            raise ValueError("Only interior waypoints may change")
        result[k] = [(round(x*1000)+offset)/1000 for x,offset in zip(original[k],step,strict=True)]
    return result


def study():
    load = family.base.retime.policy.segments.load
    src = load(*SOURCE)
    checkpoint = load(*family.CHECKPOINT)
    family.bc.verify(checkpoint)
    if (src["protocol_sha256"] != parent.arch.PROTOCOL_SHA256 or
        checkpoint["content_sha256"] != src["checkpoint_sha256"]):
        raise ValueError("Changed arch source or frozen policy")
    weights = np.asarray(checkpoint["weights"])
    arm = family.bc._changed_forearm_length(family.bc.build_arm(), .02)
    design = family.digest(arm.model_dump(mode="json"))
    groups = []
    for route in src["references"]:
        if route["design_sha256"] != design or route["split"]!="held_out":
            raise ValueError("Changed arch reference design or split")
        original = route["target_base_m"]
        if any(abs(x*1000-round(x*1000))>1e-9 for p in original for x in p):
            raise ValueError("Expected millimetre-grid targets")
        control = route["policies"]["clone"]["rows"]
        variants = {}
        for name, edit in EDITS.items():
            points = targets(original,edit)
            rows = family.policy.replay(arm,dict(target_base_m=points),weights,family.paths.PROTOCOL)
            if not edit and family.digest(rows)!=family.digest(control):
                raise ValueError("Rigid control differs from archived replay")
            variants[name] = dict(targets_base_m=points,target_sha256=family.digest(points),
                                  rows=rows,passed_sites=sum(r["passes"] for r in rows),
                                  passes_all=all(r["passes"] for r in rows),
                                  max_goal_error_m=max(r["goal_error_m"] for r in rows),
                                  paired_error_change_m=[r["goal_error_m"]-c["goal_error_m"]
                                                         for r,c in zip(rows,control,strict=True)])
        groups.append(dict(origin_m=original[0],source_task_id=route["task_id"],source_record_id=route["record_id"],
                           source_clone_rows_sha256=family.digest(control),variants=variants))
    return dict(schema="daedalus.cartesian_arch_waypoints.v1",source_sha256=SOURCE[1],
                design_sha256=design,policy="clone",checkpoint_file_sha256=family.CHECKPOINT[1],
                checkpoint_sha256=src["checkpoint_sha256"],ik_protocol=family.paths.PROTOCOL,edits_base_mm=EDITS,
                groups=groups,scope="Exploratory derivatives of four previously tested synthetic held-out arch translations. "
                "One frozen policy call per waypoint. A rejected IK call retains the last accepted joints for the next call. "
                "Negative controls excluded from task counts. Static position knots only; orientation, motion between knots, "
                "dynamic tracking and hardware unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
