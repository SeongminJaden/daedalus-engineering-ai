"""Nested-grid FK convergence on frozen joint knots, including copied controls."""
import json

import numpy as np

from . import embodiment_cartesian_segment_transfer as segment

SOURCE = ("embodiment-cartesian-segment-transfer-v1.json",
          "9e4f7ae2311cb35ec7ffe8b31ccc716ce3ba2fcb940a15bf5a88c720a3c5a1a1")
GRIDS = (25, 50, 100, 200, 400, 800)


def refine(arm, knots, targets, archived, tolerance):
    out = {k:archived[k] for k in ("status", "source_status", "source_success", "knot_errors_m",
                                    "passes_knot_position", "peak_speed_rad_s", "peak_acceleration_rad_s2")}
    if not all(k["success"] for k in knots):
        if archived["samples"] is not None or archived["status"] != "unsolved_segment":
            raise ValueError("Unsolved source segment differs")
        return dict(out, grids=None, classification_changed=None)
    q0, q1 = [np.asarray(k["retarget_q_rad"]) for k in knots]
    a,b = map(np.asarray, targets)
    fine = GRIDS[-1]
    values = []
    for i in range(fine+1):
        u = i/fine
        q, _, _ = segment.quintic(q0, q1, u, segment.DURATION)
        goal, _, _ = segment.quintic(a, b, u, segment.DURATION)
        xyz = segment.forward_kinematics(arm,q).tool_position()
        values.append((float(np.linalg.norm(xyz-goal)), segment.line_distance(xyz,a,b)))
        if i % (fine//segment.INTERVALS) == 0:
            old = archived["samples"][i//(fine//segment.INTERVALS)]
            if (old["t_s"] != u*segment.DURATION or
                    old["timed_error_m"] != values[-1][0] or old["cross_track_m"] != values[-1][1]):
                raise ValueError("Inherited grid differs from the archived FK samples")
    grids = []
    for n in GRIDS:
        samples = np.asarray(values[::fine//n])
        timed, cross = samples.argmax(axis=0)
        grids.append(dict(intervals=n, peak_timed_m=float(samples[timed,0]), timed_peak_s=float(timed/n),
                          peak_cross_track_m=float(samples[cross,1]), cross_track_peak_s=float(cross/n),
                          passes_historical_screen=bool(samples[timed,0] <= tolerance)))
    for row in grids:
        for metric in ("peak_timed_m", "peak_cross_track_m"):
            row["gap_to_finest_"+metric] = grids[-1][metric] - row[metric]
    return dict(out, grids=grids,
                classification_changed=any(g["passes_historical_screen"] != archived["passes_sampled_position"]
                                           for g in grids))


def study():
    old = segment.load(*SOURCE)
    path = segment.load(*segment.SOURCE)
    if old["source_sha256"] != segment.SOURCE[1] or old["duration_per_segment_s"] != 1:
        raise ValueError("Parent source or clock changed")
    base = segment.parent.build_arm()
    trials = {r["record_id"]:r for r in path["records"]}
    records = []
    for r in old["records"]:
        trial = trials[r["record_id"]]
        arm = segment.parent._changed_forearm_length(base,r["forearm_delta_m"])
        knots = trial["reference" if r["strategy"] == "copied" else "retarget"]
        digest = segment.parent._digest
        if digest(arm.model_dump(mode="json")) != r["design_sha256"] or digest(knots) != r["knots_sha256"]:
            raise ValueError("Arm or knot identity changed")
        parts = [refine(arm, knots[i:i+2], trial["target_base_m"][i:i+2], s, old["exploratory_segment_tolerance_m"])
                 for i,s in enumerate(r["segments"])]
        records.append({**{k:v for k,v in r.items() if k != "segments"}, "segments":parts})
    return dict(schema="daedalus.segment_convergence.v1", segment_sha256=SOURCE[1], path_sha256=segment.SOURCE[1],
                grids=GRIDS, historical_screen_m=old["exploratory_segment_tolerance_m"], records=records,
                scope="One-second quintic interpolation on frozen synthetic knots. Error gaps use the finest "
                      "sampled maximum as reference; continuous maxima, material loads and hardware unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
