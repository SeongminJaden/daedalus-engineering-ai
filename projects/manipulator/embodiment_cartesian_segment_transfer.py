"""Sample frozen waypoint transfers between knots on a common rest-to-rest clock."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_cartesian_path_transfer as parent
from .embodiment_behavior_clone_dynamics import quintic
from .embodiment_transfer_fixture import load

SOURCE = ("embodiment-cartesian-path-transfer-v1.json",
          "2739847ba1c13419a4c2532e67f85bfeb0882f036623938d7a0f9cc57c6bf4ec")
INTERVALS = 100
DURATION = 1.


def line_distance(point, start, end):
    span = end-start
    norm2 = span @ span
    t = np.clip((point-start) @ span / norm2, 0., 1.) if norm2 else 0.
    return float(np.linalg.norm(point - (start+t*span)))


def segment(arm, points, knots, tolerance):
    start, end = map(np.asarray, points)
    joints = [np.asarray(k["retarget_q_rad"]) if k["success"] else None for k in knots]
    knot_errors = [float(np.linalg.norm(forward_kinematics(arm, q).tool_position()-p)) if q is not None else None
                   for q, p in zip(joints, points, strict=True)]
    row = dict(knot_errors_m=knot_errors, source_status=[k["position_status"] for k in knots],
               source_success=[k["success"] for k in knots], samples=None, passes_sampled_position=None,
               passes_knot_position=None if None in knot_errors else max(knot_errors)<=tolerance,
               peak_timed_error_m=None, peak_cross_track_m=None, peak_speed_rad_s=None, peak_acceleration_rad_s2=None)
    if any(q is None for q in joints):
        return dict(row, status="unsolved_segment")
    a,b = joints
    samples = []
    for i in range(INTERVALS+1):
        u = i/INTERVALS
        q, _, _ = quintic(a,b,u,DURATION)
        goal, _, _ = quintic(start,end,u,DURATION)
        xyz = forward_kinematics(arm,q).tool_position()
        samples.append(dict(t_s=u*DURATION, goal_m=goal.tolist(), tool_m=xyz.tolist(),
                            timed_error_m=float(np.linalg.norm(xyz-goal)), cross_track_m=line_distance(xyz,start,end)))
    peak = max(s["timed_error_m"] for s in samples)
    return dict(row, status="assessed", samples=samples, peak_timed_error_m=peak,
                peak_cross_track_m=max(s["cross_track_m"] for s in samples), passes_sampled_position=peak<=tolerance,
                peak_speed_rad_s=float(1.875*max(abs(b-a))/DURATION),
                peak_acceleration_rad_s2=float(10/math.sqrt(3)*max(abs(b-a))/DURATION**2))


def study():
    source = load(*SOURCE)
    reference = parent.build_arm()
    if parent._digest(reference.model_dump(mode="json")) != source["reference_design_sha256"]:
        raise ValueError("Changed reference arm")
    rows = []
    tolerance = source["protocol"]["tolerance_m"]
    for r in source["records"]:
        arm = parent._changed_forearm_length(reference,r["forearm_delta_m"])
        if parent._digest(arm.model_dump(mode="json")) != r["design_sha256"]:
            raise ValueError("Changed test arm")
        points = r["target_base_m"]
        for strategy, knots in (("copied",r["reference"]), ("retarget",r["retarget"])):
            parts = [segment(arm, points[i:i+2], knots[i:i+2], tolerance) for i in range(len(points)-1)]
            expected = r["copied_position_error_m"] if strategy=="copied" else [
                k["retarget_error_m"] if k["success"] else None for k in knots]
            for i, part in enumerate(parts):
                for actual, archived in zip(part["knot_errors_m"],expected[i:i+2],strict=True):
                    if (actual is None) != (archived is None) or (actual is not None and abs(actual-archived)>1e-12):
                        raise ValueError("Archived knot error changed")
            rows.append({**{k:r[k] for k in ("task","split","task_id","design_sha256","record_id","forearm_delta_m")},
                         "strategy":strategy,"knots_sha256":parent._digest(knots),"segments":parts})
    return dict(schema="daedalus.cartesian_segment_transfer.v1", source_sha256=SOURCE[1],
                reference_design_sha256=source["reference_design_sha256"], duration_per_segment_s=DURATION,
                intervals_per_segment=INTERVALS, knot_tolerance_m=tolerance, exploratory_segment_tolerance_m=tolerance,
                records=rows, scope="Previously evaluated frozen synthetic families, no training or IK refit. "
                "Joint interpolation and base-frame Cartesian chord share the same quintic progress. Cross-track is "
                "Euclidean distance to the finite chord, independent of clock. The 1 mm knot criterion is extended "
                "exploratorily to sampled segment errors. Joint derivative maxima are analytic. Continuous Cartesian "
                "error, collision, dynamics, payload and hardware performance are unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
