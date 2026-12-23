"""Sample synchronous Cartesian tracking on the synthetic inspection-stair IK schedules.

The demo supplies timestamped sites. As in embodiment_rollout, the reference follows
a straight Cartesian line at constant speed between them. Joint interpolation follows
the archived schedule. The 5 mm knot tolerance is shown as an illustrative interior
comparison. Sampled errors do not bound the continuous maximum or model dynamics.
"""
import hashlib
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_demo_ik_schedule as schedule

PARENT = "embodiment-demo-ik-schedule-v1.json"
SHA256 = "d83261e539fd341c6bf960e3aae119db7e7006960a03bec256bb7ed5b00fbeb5"
SUBDIVISIONS = 100


def segment(arm, a, b, tolerance):
    result = dict(samples=[a["sample"],b["sample"]], times_s=[a["time_s"],b["time_s"]],
                  source_row_ids=[a["source_row_id"],b["source_row_id"]],
                  knot_statuses=[a["status"],b["status"]], assessed=False, peak=None)
    if any(r["status"] != "reached" or not r["within_limits"] for r in (a,b)):
        return result
    errors, witnesses = [], []
    for i in range(SUBDIVISIONS+1):
        t = i/SUBDIVISIONS
        q = (1-t)*np.array(a["q_rad"]) + t*np.array(b["q_rad"])
        ref = (1-t)*np.array(a["target_m"]) + t*np.array(b["target_m"])
        fk = forward_kinematics(arm,q).tool_position()
        errors.append(math.dist(fk,ref))
        witnesses.append(dict(grid_index=i,time_s=(1-t)*a["time_s"]+t*b["time_s"],
                              fk_m=fk.tolist(), reference_m=ref.tolist(), error_m=errors[-1]))
    if any(abs(errors[i]-r["residual_m"]) > 1e-12 for i,r in ((0,a),(-1,b))):
        raise ValueError("FK residual differs from the archived knot")
    result.update(assessed=True, errors_m=errors, peak=witnesses[errors.index(max(errors))],
                  peak_interior_m=max(errors[1:-1]), over_threshold_count=sum(e>tolerance for e in errors))
    return result


def study():
    raw = (schedule.DATA/PARENT).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA256:
        raise ValueError("Unexpected schedule digest")
    parent = json.loads(raw)
    doc, source = schedule.demo.load_demo(schedule.DATA/schedule.SOURCE,"development")
    if source!=parent["sources"][schedule.SOURCE] or "kinematic_rollout" not in doc["permitted_use"]:
        raise ValueError("Incompatible demonstration")
    cases = []
    for case in parent["cases"]:
        arm = schedule.demo._changed_forearm_length(schedule.demo.build_arm(),case["change_m"])
        if schedule.demo._digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
            raise ValueError("Incompatible design")
        rows = case["rows"]
        for r,s in zip(rows,doc["samples"],strict=True):
            if (r["time_s"],r["target_m"])!=(s["t"],s["xyz"]):
                raise ValueError("Schedule differs from demonstration")
        segments = [segment(arm,a,b,parent["position_tolerance_m"]) for a,b in zip(rows,rows[1:])]
        cases.append(dict(mode=case["mode"],change_m=case["change_m"],design_sha256=case["design_sha256"],
                          segments=segments))
    return dict(schema="daedalus.demo_ik_tracking.v1",source_hashes={PARENT:SHA256,**parent["sources"]},
                demo_id=doc["demo_id"], split=doc["split"], trajectory_group_id=parent["trajectory_group_id"],
                points_per_interval=SUBDIVISIONS+1, illustrative_interior_threshold_m=parent["position_tolerance_m"],
                scope=__doc__, cases_sha256=schedule.demo._digest(cases), cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
