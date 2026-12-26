"""Compare a supplied workcell's translation tracks under a fixed exposure."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import SOURCE, SHA, TRACKS, build
from scripts.screen_workcell_camera_exposure import CAMERA, CENTERS_S, FPS, moments


def checked_tracks(blob):
    doc, _ = parse(blob)
    targets = {i for i,n in enumerate(doc["nodes"]) if n.get("name") in TRACKS}
    for clip in doc.get("animations", []):
        for channel in clip["channels"]:
            target = channel["target"]
            if target.get("node") in targets and target.get("path") != "translation":
                raise ValueError("Unsupported animation on registered pin")
    return tracks(blob)


def compare(candidate):
    source, _ = build()
    reference, returned = checked_tracks(source), checked_tracks(candidate)
    scene = trimesh.load_scene(SOURCE, process=False)
    centers = {}
    for name in TRACKS:
        transform, geom = scene.graph[name]
        if not np.allclose(transform, np.eye(4), rtol=0, atol=1e-12):
            raise ValueError("Expected identity source root")
        centers[name] = scene.geometry[geom].bounds.mean(axis=0)
    rows = []
    for fps in FPS:
        for time in CENTERS_S:
            for name in TRACKS:
                if returned[name] is None:
                    rows.append(dict(fps=fps, midpoint_s=time, node=name, status="unresolved"))
                    continue
                a = moments(reference[name], centers[name], time, .5/fps, CAMERA)
                b = moments(returned[name], centers[name], time, .5/fps, CAMERA)
                rows.append(dict(fps=fps, midpoint_s=time, node=name, status="sampled",
                    centroid_error_px=float(np.linalg.norm(np.subtract(a["centroid_px"],b["centroid_px"]))),
                    source_rms_px=a["rms_spread_px"], candidate_rms_px=b["rms_spread_px"],
                    rms_difference_px=b["rms_spread_px"]-a["rms_spread_px"]))
    return dict(schema="daedalus.workcell_exposure_comparison.v1", source_sha256=SHA,
                animated_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), rows=rows,
                service_provenance_verified=False, scope="Translation tracks projected at source "
                "bounding-box centers. Candidate mesh identity, occlusion, rendering and "
                "service provenance require separate verification.")


def control():
    animated, frozen = build()
    same, static = compare(animated), compare(frozen)
    def summary(report):
        rows = [r for r in report["rows"] if r["status"]=="sampled"]
        return dict(candidate_sha256=report["candidate_sha256"], sampled=len(rows),
                    max_centroid_error_px=max((r["centroid_error_px"] for r in rows), default=None),
                    max_absolute_rms_difference_px=max((abs(r["rms_difference_px"]) for r in rows), default=None))
    return dict(schema="daedalus.workcell_exposure_controls.v1", identical=summary(same),
                frozen=summary(static), source_sha256=SHA,
                scope=same["scope"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else control(),
                     indent=2, allow_nan=False))
