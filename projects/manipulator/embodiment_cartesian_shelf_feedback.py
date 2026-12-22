"""Transfer two frozen development controllers to the previously registered shelf route."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_cartesian_position_feedforward as position

base = position.base
SHELF_ID = "c1194cc2c72de9258a170cad7c37a88b5c46285f08413eb8fb23ccc83d342087"
PANEL_SOURCE = ("embodiment-cartesian-position-feedforward-v1.json",
                "e673dd904e725cd63043ce00d849a29e4320e77043816fa2d32e153efa6a36ef")


def evaluate(route, name, control):
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(), route["forearm_delta_m"])
    if bc._digest(arm.model_dump(mode="json")) != route["design_sha256"]:
        raise ValueError("Changed design")
    trial = route["policies"][name]
    result = {**{k:v for k,v in route.items() if k != "policies"}, "policy":name,
              "reference_sha256":bc._digest(trial), "retiming":control,
              "knot_statuses":[r["ik"]["position_status"] for r in trial["rows"]],
              "segment_s":None, "runs":None}
    if control["status"] != "bounded" or not all(r["passes"] for r in trial["rows"]):
        return result
    dt = 2 * control["minimum_common_segment_s"]
    runs = []
    for hz in (400,800):
        direct = base.replay(arm, trial, dt, hz)
        targeted = base.replay(arm, trial, dt, hz, hold_acceleration=position.position_acceleration)
        if direct["sites"][0] != targeted["sites"][0]:
            raise ValueError("Initial state mismatch")
        runs.append(dict(plant_hz=hz, instantaneous=direct, position_targeted=targeted))
    return {**result, "segment_s":dt, "runs":runs}


def study():
    load = base.retime.policy.segments.load
    routes = load(*base.retime.SOURCE)
    timing = load(*base.SOURCE)
    panel = load(*PANEL_SOURCE)
    if (timing["source_sha256"] != base.retime.SOURCE[1] or panel["route_sha256"] != timing["source_sha256"]
        or (panel["control_hz"],panel["kp"],panel["kd"]) != (base.CONTROL_HZ,base.fb.KP,base.fb.KD)):
        raise ValueError("Changed route lineage or controller")
    selected = [r for r in routes["records"] if r["task_id"] == SHELF_ID]
    if (len(selected) != 2 or {r["forearm_delta_m"] for r in selected} != {-.02,.02}
        or any((r["split"],r["task"]) != ("held_out","shelf_lift") for r in selected)):
        raise ValueError("Changed shelf roster")
    by_id = {r["record_id"]:r for r in timing["results"]}
    cases = []
    with ProcessPoolExecutor(max_workers=4) as pool:
        for r in selected:
            parent = by_id[r["record_id"]]
            if any(parent[k] != r[k] for k in ("split","task_id","design_sha256","forearm_delta_m")):
                raise ValueError("Changed retiming ancestry")
            for name in ("teacher","clone"):
                cases.append(pool.submit(evaluate,r,name,parent["policies"][name]))
        cases = [f.result() for f in cases]
    return dict(schema="daedalus.cartesian_shelf_feedback.v1", sources=dict((base.retime.SOURCE,base.SOURCE,PANEL_SOURCE)),
                split="held_out", task_id=SHELF_ID, teacher_sha256=routes["teacher_sha256"],
                checkpoint_sha256=routes["checkpoint_sha256"], control_hz=base.CONTROL_HZ,
                kp=base.fb.KP,kd=base.fb.KD,phase=0,segment_duration_multiplier=2,cases=cases,
                scope="Previously evaluated synthetic shelf route. New closed-loop transfer comparison on retained IK knots. "
                      "Unloaded rigid plant, joint rest start, fixed 1 mm waypoint tolerance; approach, collision and hardware unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
