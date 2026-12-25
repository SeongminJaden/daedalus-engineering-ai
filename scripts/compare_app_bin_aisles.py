"""Compare registered bin sections and projected aisle gaps in an APP GLB."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import trimesh
from scipy.optimize import linear_sum_assignment
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

from scripts.plan_app_input_controls import ROOT, read_pinned

HEIGHTS = (.025, .05, .075)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def source_bytes():
    name = "bin-stack-16.glb"
    row = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == name)
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        blob = archive.read(name)
    if row["status"] != "verified" or digest(blob) != row["sha256"]:
        raise ValueError("Bin source digest mismatch")
    return blob


def sections(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    meshes = []
    for name in scene.graph.nodes_geometry:
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        meshes.append(mesh)
    result = []
    for z in HEIGHTS:
        boxes = []
        for mesh in meshes:
            if not mesh.bounds[0, 2] < z < mesh.bounds[1, 2]:
                continue
            cut = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
            if cut is not None and len(cut):
                xy = cut.reshape(-1, 3)[:, :2]
                boxes.append((xy.min(axis=0), xy.max(axis=0)))
        boxes.sort(key=lambda b: (round(float((b[0][0]+b[1][0])/2), 6),
                                  float((b[0][1]+b[1][1])/2)))
        axes = []
        for axis in range(2):
            intervals = sorted(set((round(float(a[axis]), 6), round(float(b[axis]), 6))
                                   for a,b in boxes))
            merged = []
            for lo, hi in intervals:
                if merged and lo <= merged[-1][1]:
                    merged[-1][1] = max(merged[-1][1], hi)
                else:
                    merged.append([lo, hi])
            axes.append([b[0]-a[1] for a,b in zip(merged, merged[1:])])
        result.append(dict(z_m=z, count=len(boxes), bounds_xy_m=[[a.tolist(),b.tolist()] for a,b in boxes],
                           projected_axis_gaps_m=axes))
    return result


def registered_bounds(source, supplied):
    """Pair section boxes by center, refusing shifts across the source spacing."""
    a, b = np.asarray(source, dtype=float), np.asarray(supplied, dtype=float)
    if a.shape != b.shape or a.ndim != 3 or a.shape[1:] != (2, 2) or not len(a):
        return None
    ac, bc = a.mean(axis=1), b.mean(axis=1)
    if len(ac) == 1:
        return b
    spacing = cKDTree(ac).query(ac, k=2)[0][:, 1].min()
    if not np.isfinite(spacing) or spacing <= 1e-12:
        return None
    cost = cdist(ac, bc)
    rows, columns = linear_sum_assignment(cost)
    if not np.array_equal(rows, np.arange(len(ac))) or np.any(cost[rows, columns] >= spacing / 2):
        return None
    return b[columns]


def compare(output, tolerance_mm):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative tolerance")
    source = source_bytes()
    rows = []
    for a,b in zip(sections(source), sections(output), strict=True):
        paired = a["count"] == b["count"] and a["count"] > 0
        aligned = registered_bounds(a["bounds_xy_m"], b["bounds_xy_m"]) if paired else None
        error = None if aligned is None else float(1000 * np.max(np.abs(np.asarray(a["bounds_xy_m"])-aligned)))
        rows.append(dict(z_m=a["z_m"], source=a, supplied=b, max_bounds_error_mm=error,
                         status="review_count" if not paired else
                                "review_correspondence" if aligned is None else
                                "within_screen" if error <= tolerance_mm else "outside_screen"))
    return dict(schema="daedalus.app_bin_aisles.v1", source_sha256=digest(source),
                supplied_sha256=digest(output), tolerance_mm=tolerance_mm, sections=rows,
                scope="Projected section bounds and axis gaps. Spatial ordering only; not a path-planning certificate.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--tolerance-mm", type=float, required=True)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.tolerance_mm), indent=2, allow_nan=False))
