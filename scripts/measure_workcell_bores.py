"""Probe fixed bushing axes at three heights in the Y-up workcell, in metres."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def radius_mm(contours, center):
    radii = []
    for points in contours:
        # Keep the full local profile, excluding bin walls and adjacent bushings.
        if np.max(np.abs(points - center)) > .032:
            continue
        if not np.array_equal(points[0], points[-1]):
            return None
        a, b = points[:-1] - center, points[1:] - center
        d = b - a
        cross = (a[:, 1] > 0) != (b[:, 1] > 0)
        hits = a[cross, 0] - a[cross, 1] * d[cross, 0] / d[cross, 1]
        if (hits > 0).sum() % 2 == 0:
            return None
        length2 = (d * d).sum(axis=1)
        if np.any(length2 == 0):
            return None
        t = np.clip(-(a * d).sum(axis=1) / length2, 0, 1)
        radii.append(float(np.linalg.norm(a + t[:, None] * d, axis=1).min() * 1000))
    return min(radii) if len(radii) == 2 else None


def recenter(profiles, center):
    """Bound one vertical probe across all heights by convex relaxation in mm."""
    from scipy.optimize import linprog
    from scipy.spatial import ConvexHull

    constraints = []
    fixed = []
    for pair in profiles:
        radius = radius_mm(pair, center)
        if radius is None or len(pair) != 2:
            return None
        fixed.append(radius)
        # The disk must fit inside both closed profiles. Taking their convex
        # hulls can overestimate available space, so recheck actual segments.
        for points in pair:
            hull = ConvexHull((points[:-1] - center) * 1000)
            constraints.extend(hull.equations)
    if not constraints:
        return None
    planes = np.asarray(constraints)
    result = linprog([0., 0., -1.], A_ub=np.c_[planes[:, :2], np.ones(len(planes))],
                     b_ub=-planes[:, 2], bounds=[(None, None), (None, None), (0, None)],
                     method="highs")
    if not result.success:
        raise ValueError(result.message)
    delta = result.x[:2]
    trial = [radius_mm(pair, center + delta / 1000) for pair in profiles]
    achieved = min(fixed)
    if None not in trial and min(trial) > achieved:
        achieved = min(trial)
    else:
        delta = np.zeros(2)
    if achieved > result.x[2] + 1e-6:
        raise ValueError("Feasible radius exceeds the convex upper bound")
    return dict(fixed_mm=min(fixed), offset_xz_mm=delta.tolist(),
                achieved_mm=achieved, upper_mm=float(result.x[2]))


def measure(mesh, centers, *, adjust=False):
    sections = {}
    profiles = [[] for _ in centers]
    for y in (.749, .766, .784):
        cut = mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
        contours = [] if cut is None else [cut.vertices[e.points][:, [0, 2]] for e in cut.entities]
        if adjust:
            for c, slices in zip(centers, profiles):
                slices.append([p for p in contours if np.max(np.abs(p - c)) <= .032])
        else:
            sections[str(y)] = [radius_mm(contours, c) for c in centers]
    if adjust:
        return [recenter(slices, c) for slices, c in zip(profiles, centers)]
    return sections


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("source_manifest", type=Path)
    parser.add_argument("--recenter", action="store_true",
                        help="Bound a common vertical probe across all sections (requires SciPy)")
    args = parser.parse_args()
    manifest = json.loads(args.source_manifest.read_text())
    centers = np.array(manifest["anchors"]["bushing"]["bounds_centers_m"])[:, [0, 2]]
    scene = trimesh.load_scene(args.mesh, process=False)
    key = "vertical_probes" if args.recenter else "radius_mm_by_y_m"
    print(json.dumps({"sha256": hashlib.sha256(args.mesh.read_bytes()).hexdigest(),
                      "source_sha256": manifest["sha256"],
                      key: measure(scene.to_mesh(), centers, adjust=args.recenter)}, indent=2))
