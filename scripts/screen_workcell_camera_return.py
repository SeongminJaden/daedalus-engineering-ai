"""Screen sampled camera evidence from a declared WEB or bound APP review."""
import argparse
import json
import math
from pathlib import Path

from scripts.audit_web_bushing_camera import GRID, VIEWS
from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.compare_complex_camera_pair import NODES
from scripts.plan_app_workcell_pair import digest

STATES = ("visible", "occluded", "target_miss", "outside_frame")
TRANSITIONS = {a + "_to_" + b for a in STATES for b in STATES}


def screen(camera, max_depth_error_mm):
    if (type(max_depth_error_mm) not in (int, float) or not math.isfinite(max_depth_error_mm)
            or max_depth_error_mm < 0):
        raise ValueError("Finite nonnegative depth cap required")
    if camera is None:
        return dict(status="unresolved", witnesses=[], reason="camera_not_available")
    if camera.get("grid") != GRID or camera.get("views") != list(VIEWS):
        raise ValueError("Camera grid or views differ from registration")
    rows = camera.get("rows")
    expected = {(node, view) for node in NODES for view in VIEWS}
    if not isinstance(rows, list) or len(rows) != len(expected):
        raise ValueError("Incomplete camera roster")
    seen, witnesses, unresolved = set(), [], []
    for row in rows:
        key = (row["node"], row["view"])
        if key not in expected or key in seen:
            raise ValueError("Unknown or duplicate camera site")
        seen.add(key)
        transitions = row["transitions"]
        if (not isinstance(transitions, dict) or not set(transitions) <= TRANSITIONS
                or any(type(n) is not int or n < 0 for n in transitions.values())
                or sum(transitions.values()) != GRID * GRID):
            raise ValueError("Invalid ray counts")
        depth = row.get("max_paired_visible_depth_error_mm")
        if depth is not None and (type(depth) not in (int, float) or not math.isfinite(depth) or depth < 0):
            raise ValueError("Invalid depth error")
        paired = transitions.get("visible_to_visible", 0)
        if (paired == 0) != (depth is None):
            raise ValueError("Depth evidence conflicts with paired visibility")
        lost = sum(transitions.get("visible_to_" + state, 0) for state in STATES if state != "visible")
        gained = sum(transitions.get(state + "_to_visible", 0) for state in STATES if state != "visible")
        reasons = []
        if lost:
            reasons.append("source_visibility_lost")
        if gained:
            reasons.append("visibility_added")
        if depth is not None and depth > max_depth_error_mm:
            reasons.append("depth_cap_exceeded")
        if depth is None:
            unresolved.append(dict(node=key[0], view=key[1]))
        if reasons:
            witnesses.append(dict(node=key[0], view=key[1], lost=lost, gained=gained,
                                  max_paired_visible_depth_error_mm=depth, reasons=reasons))
    return dict(status="failed" if witnesses else "unresolved" if unresolved else "within_sampled_caps",
                witnesses=witnesses, unresolved=unresolved)


def review(packet, max_depth_error_mm):
    if type(max_depth_error_mm) not in (int, float) or not math.isfinite(max_depth_error_mm) or max_depth_error_mm < 0:
        raise ValueError("Finite nonnegative depth cap required")
    if packet.get("schema") == "daedalus.web_high_detail_review.v1" and packet.get("track") == "web":
        if packet.get("source_sha256") != PINS[tuple(PINS)[1]]:
            raise ValueError("Unexpected WEB source")
        if not digest(packet.get("output_sha256")):
            raise ValueError("Invalid WEB output identity")
        c = packet["camera"]
        camera = None if c.get("status") != "sampled" else dict(
            grid=GRID, views=list(VIEWS), rows=c.get("samples"))
        cases = [dict(source_sha256=packet["source_sha256"], output_sha256=packet["output_sha256"],
                      camera=screen(camera, max_depth_error_mm))]
    elif packet.get("schema") == "daedalus.app_bound_workcell_pair.v1":
        if packet.get("status") != "declared_bound":
            return dict(status="unresolved", cases=[], spending_authorized=False)
        comparison = packet["comparison"]
        if comparison.get("schema") != "daedalus.app_workcell_pair_review.v1":
            raise ValueError("Unexpected APP comparison")
        rows = comparison["cases"]
        if len(rows) != len(PINS) or {r["file"] for r in rows} != set(PINS):
            raise ValueError("Incomplete APP roster")
        cases = []
        for row in rows:
            if row["source_sha256"] != PINS[row["file"]] or not digest(row.get("output_sha256")):
                raise ValueError("Changed APP source")
            cases.append(dict(file=row["file"], source_sha256=row["source_sha256"],
                              output_sha256=row["output_sha256"],
                              camera=screen(row.get("camera"), max_depth_error_mm)))
    else:
        raise ValueError("Expected WEB review or declared-bound APP review")
    statuses = {case["camera"]["status"] for case in cases}
    return dict(schema="daedalus.workcell_camera_screen.v1",
                status="failed" if "failed" in statuses else "unresolved" if "unresolved" in statuses
                else "within_sampled_caps", max_depth_error_mm=max_depth_error_mm, cases=cases,
                spending_authorized=False, evidence_authenticity_verified=False,
                scope="Static sampled visibility and paired depth only. No detector or continuous image guarantee.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("review", type=Path, nargs="?")
    p.add_argument("--control", action="store_true", help="Run local synthetic identity and shifted controls")
    p.add_argument("--max-depth-error-mm", type=float, required=True)
    args = p.parse_args()
    if bool(args.review) == args.control:
        p.error("Provide a review file or --control")
    if args.control:
        from scripts.review_web_high_detail_receipt import control
        runs = {label: review(control(label == "shifted")["review"], args.max_depth_error_mm)
                for label in ("identity", "shifted")}
        result = dict(schema="daedalus.workcell_camera_controls.v1", synthetic=True,
                      cap_mm=args.max_depth_error_mm, runs=runs)
    else:
        result = review(json.loads(args.review.read_bytes()), args.max_depth_error_mm)
    print(json.dumps(result, indent=2, allow_nan=False))
