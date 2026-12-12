"""Bound adjacent support-height differences for equal roller rotations from the archived pose."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from scripts.measure_workcell_roller_turn import roller_profiles


def signed_extrema(left, right, axis_height_difference):
    # At edge normals the active support vertex changes. Between changes
    # the step is a constant plus (right_vertex - left_vertex) dot normal.
    # Enumerating all vertex pairs includes the stationary directions for
    # each active pair. Inactive pairs merely supply extra evaluation sites.
    boundaries = [ConvexHull(v).equations[:, :2] for v in (left, right)]
    vectors = (right[:, None] - left).reshape(-1, 2)
    lengths = np.linalg.norm(vectors, axis=1)
    stationary = vectors[lengths > 0] / lengths[lengths > 0, None]
    normals = np.vstack([*boundaries, stationary, -stationary])
    steps = (right @ normals.T).max(axis=0) - (left @ normals.T).max(axis=0) + axis_height_difference
    result = {}
    for name, index in (("minimum", steps.argmin()), ("maximum", steps.argmax())):
        result[name] = dict(step_mm=float(steps[index]), normal_xy=normals[index].tolist())
    return result


def measure(path, axes, count=65536):
    # Each hull contributes a support function h(n) = max(v dot n).
    angles = np.arange(count) * (2 * np.pi / count)
    directions = np.array([np.cos(angles), np.sin(angles)])
    radii, heights, hulls = [], [], []
    for axis, points in zip(axes, roller_profiles(path, axes, 0.300), strict=True):
        vertices = points[ConvexHull(points).vertices]
        hulls.append(vertices)
        radii.append(np.linalg.norm(vertices, axis=1).max())
        heights.append((vertices @ directions).max(axis=0) + axis[1] * 1000)
    pairs = []
    for i, step in enumerate(np.diff(heights, axis=0)):
        j = int(np.argmax(np.abs(step)))
        peak = abs(step[j])
        # A support change is bounded by the hull radius times the chord
        # between two unit normals. The closest sample is at most half a bin away.
        error = (radii[i] + radii[i+1]) * 2 * np.sin(np.pi / (2 * count))
        pairs.append(dict(left=i, right=i+1, sampled_signed_step_mm=float(step[j]),
                          support_normal_rad=float(angles[j]), upper_abs_step_mm=float(peak+error),
                          continuous=signed_extrema(hulls[i], hulls[i+1], 1000*(axes[i+1][1]-axes[i][1]))))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), pairs=pairs)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    directory = cli.parse_args().directory
    manifest = json.loads((directory / "manifest.json").read_text())
    axes = sorted(c[:2] for c in manifest["anchors"]["roller"]["bounds_centers_m"])
    source = measure(directory / "workcell.glb", axes)
    if source["sha256"] != manifest["sha256"]:
        cli.error("Source digest differs from workcell manifest")
    print(json.dumps(dict(job=400, follower_width_m=0.300, angle_samples=65536,
                          source=source, decoded=measure(directory / "decoded.glb", axes)),
                     indent=2, allow_nan=False))
