"""Measure sampled pin visibility during commanded lifts in a local workcell GLB."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_visibility_return import compare as visibility
from scripts.prepare_complex_workcell_motion import TRACKS, build


def lift_mm(track, time):
    if track is None:
        return None
    _, keys, xyz = track
    return float((np.interp(time, keys, xyz[:, 1]) - xyz[0, 1]) * 1000)


def compare(candidate, threshold_mm=15., views=("elevated",), times=(.25, .5, .75)):
    if not np.isfinite(threshold_mm) or threshold_mm <= 0:
        raise ValueError("Expected positive finite lift threshold")
    report = visibility(candidate, views=views, times=times)
    result = dict(schema="daedalus.web_lift_visibility.v1",
                  source_sha256=report["source_sha256"],
                  candidate_sha256=report["candidate_sha256"],
                  threshold_mm=threshold_mm, status=report["status"], rows=[],
                  scope="Fixed source-projected rays at the listed times. Raised means root Y "
                        "displacement from clip start reaches the threshold. Visibility is "
                        "opaque triangle intersection, not rendered detection or continuous exposure.")
    if report["status"] != "measured":
        result["reason"] = report.get("reason", "Unresolved geometry")
        return result
    source, _ = build()
    reference, supplied = tracks(source), tracks(candidate)
    for row in report["rows"]:
        name, time = row["node"], row["time_s"]
        a, b = lift_mm(reference[name], time), lift_mm(supplied[name], time)
        if a is None or b is None:
            raise ValueError("Unresolved pin motion in measured visibility report")
        counts = dict(source_visible=0, supplied_visible=0,
                      source_visible_raised=0, supplied_visible_raised=0)
        for transition, count in row["transitions"].items():
            before, after = transition.split("_to_")
            if before == "visible":
                counts["source_visible"] += count
                counts["source_visible_raised"] += count if a >= threshold_mm else 0
            if after == "visible":
                counts["supplied_visible"] += count
                counts["supplied_visible_raised"] += count if b >= threshold_mm else 0
        result["rows"].append(dict(time_s=time, view=row["view"], node=name,
                                   source_lift_mm=a, supplied_lift_mm=b,
                                   source_raised=a >= threshold_mm,
                                   supplied_raised=b >= threshold_mm,
                                   rays=sum(row["transitions"].values()), **counts))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--threshold-mm", type=float, default=15.)
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.threshold_mm), indent=2, allow_nan=False))
