"""Probe fixed bushing axes at three heights in the Y-up workcell, in metres."""
import argparse
from collections import deque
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


def search_gauge(profiles, center, gauge_mm, max_boxes=4096):
    """Classify one radius with a bounded search on actual segment distances."""
    if not np.isfinite(gauge_mm) or gauge_mm <= 0 or max_boxes < 1:
        raise ValueError("Expected a positive finite gauge radius and search budget")
    seed = recenter(profiles, center)
    if seed is None:
        return None
    lower, upper = seed["achieved_mm"], seed["upper_mm"]
    witness = seed["offset_xz_mm"]
    boxes = 0
    # A small outward margin keeps floating point equality inconclusive.
    margin = 1e-9
    def result(outcome):
        return dict(outcome=outcome, boxes=boxes, witness_offset_xz_mm=witness,
                    achieved_mm=lower, upper_mm=upper)

    if lower >= gauge_mm + margin:
        return result("admitted")
    if upper < gauge_mm - margin:
        return result("excluded")
    rings = [(ring - center) * 1000 for pair in profiles for ring in pair]
    # Every feasible disk fits in every profile's axis-aligned bounding box.
    lo = np.max([r.min(axis=0) for r in rings], axis=0) + gauge_mm - margin
    hi = np.min([r.max(axis=0) for r in rings], axis=0) - gauge_mm + margin
    if np.any(hi < lo):
        return result("excluded")
    a = np.concatenate([r[:-1] for r in rings])
    d = np.concatenate([np.diff(r, axis=0) for r in rings])
    length2 = np.einsum("ij,ij->i", d, d)
    queue = deque([(lo, hi)])
    while queue and boxes < max_boxes:
        lo, hi = queue.popleft()
        mid = (lo + hi) / 2
        boxes += 1
        v = mid - a
        t = np.clip(np.einsum("ij,ij->i", v, d) / length2, 0, 1)
        distance = float(np.linalg.norm(v - t[:, None] * d, axis=1).min())
        # Unsigned distance to the segment union is 1-Lipschitz, even
        # outside a ring. The independent interior check is required for fit.
        if distance + np.linalg.norm(hi - mid) < gauge_mm - margin:
            continue
        if distance > lower:
            trial = [radius_mm(pair, center + mid / 1000) for pair in profiles]
            if None not in trial and min(trial) > lower:
                lower, witness = min(trial), mid.tolist()
                if lower >= gauge_mm + margin:
                    return result("admitted")
        axis = int(np.argmax(hi - lo))
        left, right = hi.copy(), lo.copy()
        left[axis] = right[axis] = mid[axis]
        queue.extend(((lo, left), (right, hi)))
    return result("unresolved" if queue else "excluded")


def measure(mesh, centers, *, adjust=False, gauge_mm=None):
    sections = {}
    profiles = [[] for _ in centers]
    for y in (.749, .766, .784):
        cut = mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
        contours = [] if cut is None else [cut.vertices[e.points][:, [0, 2]] for e in cut.entities]
        if adjust or gauge_mm is not None:
            for c, slices in zip(centers, profiles):
                slices.append([p for p in contours if np.max(np.abs(p - c)) <= .032])
        else:
            sections[str(y)] = [radius_mm(contours, c) for c in centers]
    if gauge_mm is not None:
        return [search_gauge(slices, c, gauge_mm) for slices, c in zip(profiles, centers)]
    if adjust:
        return [recenter(slices, c) for slices, c in zip(profiles, centers)]
    return sections


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("source_manifest", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--gauge-mm", type=float, help="Search for a straight gauge of this radius in mm")
    mode.add_argument("--recenter", action="store_true",
                        help="Bound a common vertical probe across all sections (requires SciPy)")
    args = parser.parse_args()
    manifest = json.loads(args.source_manifest.read_text())
    centers = np.array(manifest["anchors"]["bushing"]["bounds_centers_m"])[:, [0, 2]]
    scene = trimesh.load_scene(args.mesh, process=False)
    key = "vertical_probes" if args.recenter else "radius_mm_by_y_m"
    if args.gauge_mm is not None:
        key = "gauge_results"
    print(json.dumps({**({"gauge_radius_mm": args.gauge_mm} if args.gauge_mm is not None else {}),
                      "sha256": hashlib.sha256(args.mesh.read_bytes()).hexdigest(),
                      "source_sha256": manifest["sha256"],
                      key: measure(scene.to_mesh(), centers, adjust=args.recenter, gauge_mm=args.gauge_mm)}, indent=2))
