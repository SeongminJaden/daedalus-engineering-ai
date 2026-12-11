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


def measure(mesh, centers):
    sections = {}
    for y in (.749, .766, .784):
        cut = mesh.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
        contours = [] if cut is None else [cut.vertices[e.points][:, [0, 2]] for e in cut.entities]
        sections[str(y)] = [radius_mm(contours, c) for c in centers]
    return sections


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    parser.add_argument("source_manifest", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.source_manifest.read_text())
    centers = np.array(manifest["anchors"]["bushing"]["bounds_centers_m"])[:, [0, 2]]
    scene = trimesh.load_scene(args.mesh, process=False)
    print(json.dumps(dict(sha256=hashlib.sha256(args.mesh.read_bytes()).hexdigest(),
                          source_sha256=manifest["sha256"],
                          radius_mm_by_y_m=measure(scene.to_mesh(), centers)), indent=2))
