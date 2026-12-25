"""Measure the synthetic workcell height field at fixed world-space XY probes."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import trimesh


def probe_hits(mesh):
    triangles = mesh.triangles
    lower = triangles[:, :, :2].min(axis=1)
    upper = triangles[:, :, :2].max(axis=1)
    # Different offsets avoid systematic sampling along the source diagonals.
    # Every point in a triangle lies within the largest vertex-to-centroid
    # distance. Querying this radius preserves all possible projected hits.
    centers = triangles[:, :, :2].mean(axis=1)
    radius = float(np.linalg.norm(triangles[:, :, :2] - centers[:, None, :], axis=2).max())
    tree = cKDTree(centers)
    for x in (np.arange(17) + .37) / 17:
        for y in (np.arange(17) + .61) / 17:
            nearby = np.asarray(sorted(tree.query_ball_point([x, y], radius + 1e-12)), dtype=int)
            mask = ((lower[nearby, 0] <= x) & (x <= upper[nearby, 0]) &
                    (lower[nearby, 1] <= y) & (y <= upper[nearby, 1]))
            hits = []
            for index in nearby[mask]:
                a, b, c = triangles[index]
                basis = np.column_stack((b[:2] - a[:2], c[:2] - a[:2]))
                if abs(np.linalg.det(basis)) < 1e-16:
                    continue
                u, v = np.linalg.solve(basis, [x - a[0], y - a[1]])
                if min(u, v, 1 - u - v) >= -1e-12:
                    hits.append((index, (1-u-v, u, v), a[2] + u * (b[2] - a[2]) + v * (c[2] - a[2])))
            yield x, y, hits


def sample_residuals(blob):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb").to_mesh()
    residuals = []
    missing = ambiguous = 0
    for x, y, hits in probe_hits(mesh):
        heights = [hit[2] for hit in hits]
        if not heights:
            missing += 1
            residuals.append(np.nan)
        elif np.ptp(heights) > 1e-9:
            ambiguous += 1
            residuals.append(np.nan)
        else:
            reference = .005 * np.sin(8 * np.pi * x) * np.cos(6 * np.pi * y)
            residuals.append(1000 * (np.mean(heights) - reference))
    return np.asarray(residuals), missing, ambiguous


def error_metrics(values):
    if not np.all(np.isfinite(values)):
        return dict(rms_mm=None, max_abs_mm=None)
    return dict(rms_mm=float(np.sqrt(np.mean(np.square(values)))),
                max_abs_mm=float(np.max(np.abs(values))))


def evaluate(blob, reference_blob=None):
    values, missing, ambiguous = sample_residuals(blob)
    result = dict(sha256=hashlib.sha256(blob).hexdigest(), probes=len(values),
                  measured=len(values) - missing - ambiguous, missing=missing,
                  ambiguous=ambiguous, **error_metrics(values))
    if reference_blob is not None:
        baseline, _, _ = sample_residuals(reference_blob)
        displacement = values - baseline
        result["source_comparison"] = dict(
            source_sha256=hashlib.sha256(reference_blob).hexdigest(),
            paired=int(np.isfinite(displacement).sum()), **error_metrics(displacement))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path)
    parser.add_argument("--reference", type=Path, help="Compare heights with a source GLB on the same grid")
    args = parser.parse_args()
    reference = args.reference.read_bytes() if args.reference else None
    print(json.dumps(evaluate(args.glb.read_bytes(), reference), indent=2))
