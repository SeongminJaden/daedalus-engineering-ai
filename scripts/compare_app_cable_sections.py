"""Compare registered cross-sections of the synthetic APP cable bundle."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import trimesh

from scripts.plan_app_input_controls import ROOT, read_pinned
from scripts.compare_app_bin_aisles import registered_bounds

PLANES = (.15, .30, .45)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def source_bytes():
    name = "cable-bundle-16.glb"
    row = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == name)
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        blob = archive.read(name)
    if row["status"] != "verified" or digest(blob) != row["sha256"]:
        raise ValueError("Cable source digest mismatch")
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
    for x in PLANES:
        spans = []
        for mesh in meshes:
            cut = trimesh.intersections.mesh_plane(mesh, [1, 0, 0], [x, 0, 0])
            if cut is None or not len(cut):
                continue
            points = cut.reshape(-1, 3)[:, 1:]
            spans.append([points.min(axis=0), points.max(axis=0)])
        spans.sort(key=lambda b: float((b[0][0]+b[1][0])/2))
        centers = np.array([(a+b)/2 for a,b in spans]).reshape(-1, 2)
        widths = np.array([b-a for a,b in spans]).reshape(-1, 2)
        gaps = np.diff(centers[:, 0]) - (widths[1:, 0]+widths[:-1, 0])/2
        result.append(dict(x_m=x, count=len(spans), centers_yz_m=centers.tolist(),
                           widths_yz_m=widths.tolist(), projected_y_gaps_m=gaps.tolist()))
    return result


def compare(output, tolerance_mm):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative tolerance")
    source = source_bytes()
    rows = []
    for ref, got in zip(sections(source), sections(output), strict=True):
        paired = ref["count"] == got["count"] and ref["count"] > 0
        error = None
        aligned = None
        if paired:
            def bounds(row):
                centers = np.asarray(row["centers_yz_m"])
                half = np.asarray(row["widths_yz_m"]) / 2
                return np.stack((centers - half, centers + half), axis=1)

            aligned = registered_bounds(bounds(ref), bounds(got))
            if aligned is not None:
                centers = aligned.mean(axis=1)
                widths = aligned[:, 1] - aligned[:, 0]
                gaps = np.diff(centers[:, 0]) - (widths[1:, 0] + widths[:-1, 0]) / 2
                error = 1000 * max(float(np.max(np.abs(np.asarray(ref[k])-value)))
                                   for k, value in (("centers_yz_m", centers),
                                                    ("widths_yz_m", widths),
                                                    ("projected_y_gaps_m", gaps)))
                if error < 1e-12:  # Roundoff from reconstructing bounds.
                    error = 0.
        rows.append(dict(source=ref, supplied=got, max_error_mm=error,
                         status="review_count" if not paired else
                                "review_correspondence" if aligned is None else
                                "within_screen" if error <= tolerance_mm else "outside_screen"))
    return dict(schema="daedalus.app_cable_sections.v1", source_sha256=digest(source),
                supplied_sha256=digest(output), tolerance_mm=tolerance_mm, sections=rows,
                scope="Projected section bounds registered by center within half the source spacing. "
                      "Spatial correspondence only; "
                      "merged nodes and full strand identity require review.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--tolerance-mm", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.tolerance_mm), indent=2, allow_nan=False))
