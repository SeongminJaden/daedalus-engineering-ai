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


def follows_hinge(scene, node):
    while node != scene.graph.base_frame and node != "hinge":
        node = scene.graph.transforms.parents[node]
    return node == "hinge"


def match_vertices(vertices, corners):
    return np.array([vertices[np.linalg.norm(vertices-point, axis=1).argmin()] for point in corners])


def attached_corners(scene, corners):
    """Match source box corners to moving vertices once, in the closed pose."""
    moving = []
    for node in scene.graph.nodes_geometry:
        if follows_hinge(scene, node):
            transform, mesh = scene.graph[node]
            moving.append(trimesh.transform_points(scene.geometry[mesh].vertices, transform))
    if not moving:
        return None
    return match_vertices(np.vstack(moving), corners)


def check(reference, candidate, tolerance_mm, *, check_cover=False, check_base=False):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Tolerance must be finite and nonnegative")
    corners, _ = replay(reference)
    source = trimesh.load_scene(reference, process=False)
    reference_frame, _ = source.graph["hinge"]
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
    result.update(maximum_corner_motion_error_mm=errors, passes=max(errors.values()) <= tolerance_mm)
    if check_base:
        if "base" not in scene.graph.nodes_geometry:
            result.update(passes=False, reason="Missing named base mesh")
            return result
        original, source_mesh = source.graph["base"]
        base_corners = np.unique(trimesh.transform_points(source.geometry[source_mesh].vertices, original), axis=0)
        transform, mesh = scene.graph["base"]
        matched = match_vertices(trimesh.transform_points(scene.geometry[mesh].vertices, transform), base_corners)
        moves = follows_hinge(scene, "base")
        base_errors = {}
        for degrees in (0, -90, -45, 45, 90):
            actual = displaced(matched, frame, degrees) if moves else matched
            base_errors[str(degrees)] = float(1000*np.linalg.norm(actual-base_corners, axis=1).max())
        result["fixed_base_corner_error_mm"] = base_errors
        result["passes"] = result["passes"] and max(base_errors.values()) <= tolerance_mm
    if check_cover:
        matched = attached_corners(scene, corners)
        if matched is None:
            result.update(passes=False, reason="Hinge carries no mesh vertices")
            return result
        cover_errors = {}
        for degrees in (0, -90, -45, 45, 90):
            expected = displaced(corners, reference_frame, degrees)
            actual = displaced(matched, frame, degrees)
            cover_errors[str(degrees)] = float(1000*np.linalg.norm(actual-expected, axis=1).max())
        result["attached_cover_corner_error_mm"] = cover_errors
        result["passes"] = result["passes"] and max(cover_errors.values()) <= tolerance_mm
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--tolerance-mm", type=float, required=True)
    parser.add_argument("--check-cover", action="store_true", help="Also track the eight cover corners on hinge-attached mesh geometry")
    parser.add_argument("--check-base", action="store_true", help="Track the named base corners against their fixed reference locations")
    args = parser.parse_args()
    result = check(args.reference, args.candidate, args.tolerance_mm, check_cover=args.check_cover, check_base=args.check_base)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passes"] else 1)
