"""Compare the action of two named hinge frames on the reference cover corners."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_hinge_datum import replay


def displaced(points, frame, degrees):
    turn = trimesh.transformations.rotation_matrix(np.deg2rad(degrees), [0, 0, 1])
    return trimesh.transform_points(points, frame @ turn @ np.linalg.inv(frame))


def check(reference, candidate, tolerance_mm):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Tolerance must be finite and nonnegative")
    corners, _ = replay(reference)
    reference_frame, _ = trimesh.load_scene(reference, process=False).graph["hinge"]
    scene = trimesh.load_scene(candidate, process=False)
    result = dict(reference_sha256=hashlib.sha256(reference.read_bytes()).hexdigest(),
                  candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),
                  tolerance_mm=tolerance_mm)
    if "hinge" not in scene.graph.nodes:
        return dict(**result, passes=False, reason="Missing named hinge frame")
    frame, _ = scene.graph["hinge"]
    errors = {}
    for degrees in (-90, -45, 45, 90):
        expected = displaced(corners, reference_frame, degrees)
        actual = displaced(corners, frame, degrees)
        errors[str(degrees)] = float(1000*np.linalg.norm(actual-expected, axis=1).max())
    return dict(**result, maximum_corner_motion_error_mm=errors, passes=max(errors.values()) <= tolerance_mm)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--tolerance-mm", type=float, required=True)
    args = parser.parse_args()
    result = check(args.reference, args.candidate, args.tolerance_mm)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passes"] else 1)
