"""Apply local, task-specific acceptance gates to a workcell gauge/camera review."""
import argparse
import json
import math
from pathlib import Path

from scripts import review_workcell_gauge_camera as study

REQUIRED_VIEWS = ("axial", "oblique")
DEPTH_LIMIT_MM = .020


def decide(review, depth_limit_mm=DEPTH_LIMIT_MM):
    if type(depth_limit_mm) not in (float, int) or not math.isfinite(depth_limit_mm) or depth_limit_mm <= 0:
        raise ValueError("Invalid depth limit")
    gauge = review.get("gauge", {}).get("status")
    gauge_gate = ("pass" if gauge == "no_surface_intrusion" else
                  "fail" if gauge == "surface_intrusion" else "unresolved")
    rows = review.get("camera", [])
    by_view = {r["view"]: r for r in rows}
    if len(by_view) != len(rows):
        raise ValueError("Duplicate camera view")
    views = {}
    for view in REQUIRED_VIEWS:
        row = by_view.get(view)
        if row is None:
            views[view] = "unresolved"
            continue
        transitions = row.get("transitions", {})
        depth = row.get("max_paired_visible_depth_error_mm")
        allowed = {"outside_frame", "target_miss", "occluded", "visible"}
        if (not transitions or any(len(k.split("_to_")) != 2 or
                not set(k.split("_to_")) <= allowed or type(v) is not int or v < 0
                for k, v in transitions.items()) or sum(transitions.values()) != study.GRID**2):
            views[view] = "unresolved"
            continue
        lost = sum(n for k, n in transitions.items() if k.startswith("visible_to_") and k != "visible_to_visible")
        gained = sum(n for k, n in transitions.items() if k.endswith("_to_visible") and k != "visible_to_visible")
        if (row.get("lost_visible"), row.get("gained_visible")) != (lost, gained):
            views[view] = "unresolved"
            continue
        if lost or gained:
            views[view] = "fail"
        elif (not transitions.get("visible_to_visible", 0) or depth is None
              or type(depth) not in (int, float) or not math.isfinite(depth) or depth < 0):
            views[view] = "unresolved"
        else:
            views[view] = "pass" if depth <= depth_limit_mm else "fail"
    camera_gate = ("fail" if "fail" in views.values() else
                   "unresolved" if "unresolved" in views.values() else "pass")
    gates = (gauge_gate, camera_gate)
    return dict(gauge=gauge_gate, camera=camera_gate, views=views,
                decision="fail" if "fail" in gates else "unresolved" if "unresolved" in gates else "pass")


def audit(candidate):
    result = study.audit(candidate)
    return dict(schema="daedalus.workcell_gauge_camera_gate.v1",
                source_sha256=result["source_sha256"], candidate_sha256=result["candidate_sha256"],
                node=result["node"], limits=dict(paired_depth_mm=DEPTH_LIMIT_MM,
                required_views=list(REQUIRED_VIEWS), allowed_visibility_changes=0),
                gates=decide(result), scope="Local one-bushing screen with illustrative limits. "
                "Reverse view is diagnostic. A pass does not verify service origin, full-scene quality or contact.")


def controls():
    source = study.source_bytes(study.SOURCE)
    return dict(schema="daedalus.workcell_gauge_camera_gate_controls.v1", cases={
        key: audit(blob) for key, blob in (("source", source), ("12", study.quantize(source, 12)[0]),
            ("14", study.quantize(source, 14)[0]), ("shifted", study.shifted(source)))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > study.MAX_BYTES:
        p.error("GLB exceeds local size limit")
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(), indent=2, allow_nan=False))
