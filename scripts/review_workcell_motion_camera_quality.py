"""Review motion, bushing geometry and sampled camera ownership of one local GLB."""
import argparse
import json
import math
from pathlib import Path

from scripts import audit_workcell_motion_return_quality as motion
from scripts import review_workcell_camera_receipt as camera
from scripts.prepare_complex_workcell_motion import build

TIMES = (.375, .5)
DEPTH_LIMIT_MM = .1


def camera_gate(measurements):
    if len(measurements) != len(TIMES) or [r.get("time_s") for r in measurements] != list(TIMES):
        return "unresolved"
    unresolved = False
    for r in measurements:
        if r.get("status") != "measured":
            unresolved = True
            continue
        rows = r.get("rows", [])
        by_target = {(row["view"], row["target"]): row for row in rows}
        if len(by_target) != len(rows):
            raise ValueError("Duplicate camera target")
        for view in camera.VIEWS_USED:
            for target in camera.TRACKS:
                row = by_target.get((view, target))
                if not row or row.get("status") != "sampled" or not row.get("source_cells"):
                    unresolved = True
                    continue
                if row.get("lost_cells") or row.get("gained_cells"):
                    return "fail"
                depth = row.get("max_paired_depth_error_mm")
                if not row.get("retained_cells") or type(depth) not in (float, int) or not math.isfinite(depth) or depth < 0:
                    unresolved = True
                elif depth > DEPTH_LIMIT_MM:
                    return "fail"
    return "unresolved" if unresolved else "pass"


def audit(candidate):
    if len(candidate) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    quality = motion.audit(candidate)
    frames = [camera.measure(candidate, t) for t in TIMES]
    cg = camera_gate(frames)
    if any(f["source_sha256"] != quality["source_sha256"] or
           f["output_sha256"] != quality["candidate_sha256"] for f in frames):
        raise ValueError("Inconsistent source or candidate identity")
    gates = dict(motion=quality["motion_pass"], geometry=quality["geometry_pass"], camera=cg)
    decision = ("fail" if not gates["motion"] or not gates["geometry"] or cg == "fail" else
                "unresolved" if cg == "unresolved" else "pass")
    return dict(schema="daedalus.workcell_motion_camera_quality.v1",
                source_sha256=quality["source_sha256"], candidate_sha256=quality["candidate_sha256"],
                limits=dict(times_s=list(TIMES), camera_depth_mm=DEPTH_LIMIT_MM),
                motion_geometry=quality, camera_frames=frames, gates=gates, decision=decision,
                scope="Local synthetic scene review. Camera thresholds are illustrative and sampled. "
                      "No rendered detection, full-scene quality or service provenance is established.")


def controls():
    source, frozen = build()
    from scripts.screen_complex_bushing_quantization import quantize
    return dict(schema="daedalus.workcell_motion_camera_controls.v1", cases={
        key: audit(blob) for key, blob in (("source", source), ("rounded12", quantize(source, 12)[0]),
                                         ("rounded14", quantize(source, 14)[0]), ("frozen", frozen))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?", help="Local GLB; default runs synthetic controls")
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > 256 * 1024 * 1024:
        p.error("GLB exceeds local size limit")
    print(json.dumps(audit(args.candidate.read_bytes()) if args.candidate else controls(), indent=2, allow_nan=False))
