"""Intersect marker-registered inspection rays with the frozen source workcell."""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import ConvexHull

from scripts.marker_range_control import planar_change, transfer_change
from scripts.measure_roller_visibility import first_hits
from scripts.replay_marker_bushing_assignment import site_offsets


def observe(scene, positions):
    x, z = positions.T
    depth = np.full(len(x), -np.inf)
    owners = np.full(len(x), "", dtype=object)
    for mesh in scene.dump():
        low, high = mesh.bounds[:, [0, 2]]
        mask = (x >= low[0]) & (x <= high[0]) & (z >= low[1]) & (z <= high[1])
        if not mask.any():
            continue
        heights, names = first_hits([(mesh.metadata["name"], mesh)], 1, 1, x[mask], z[mask])
        closer = heights > depth[mask]
        indices = np.flatnonzero(mask)[closer]
        depth[indices], owners[indices] = heights[closer], names[closer]
    return depth, owners


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    parser.add_argument("--candidate-views", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-annulus", action="store_true",
                      help="Compare five depth samples with the nominal source bushing pattern")
    mode.add_argument("--annulus-export", type=Path,
                      help="Replay the five depth samples on the archived decoded workcell using source reference heights")
    mode.add_argument("--check-floor-rays", action="store_true",
                      help="Locate floor returns inside or outside each intended source bushing footprint")
    mode.add_argument("--compare-export", type=Path,
                        help="Compare first surfaces at identical rays on the archived job 400 export")
    args = parser.parse_args()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    record = json.loads((archive / "marker-web-402.json").read_text())
    hashes = json.loads((archive / "workcell-web-400-tray-localization.json").read_text())
    sites = site_offsets(args.workcell, hashes["mesh_sha256"]["workcell.glb"])
    scene = trimesh.load_scene(args.workcell, process=False)
    transform, geometry = scene.graph["tag17"]
    tag = scene.geometry[geometry].copy().apply_transform(transform)
    nominal = tag.bounds.mean(axis=0)[[0, 2]] + np.asarray(list(sites.values())) / 1000
    source_views = record["mixed"]["views"]
    candidate = json.loads(args.candidate_views.read_text()) if args.candidate_views else record["restored"]["views"]
    if source_views.keys() != candidate.keys():
        parser.error("Expected the six archived camera widths")
    positions = [nominal]
    widths = []
    for width, reference in source_views.items():
        change = planar_change(reference, candidate[width], int(width))
        if change is not None:
            displacement = [transfer_change(change, *offset)[:2] for offset in sites.values()]
            positions.append(nominal + np.asarray(displacement) / 1000)
            widths.append(width)
    heights, owners = observe(scene, np.vstack(positions))
    heights, owners = heights.reshape(-1, len(sites)), owners.reshape(-1, len(sites))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    export_path = args.annulus_export or args.compare_export
    if export_path:
        digest = hashlib.sha256(export_path.read_bytes()).hexdigest()
        if digest != hashes["mesh_sha256"]["decoded.glb"]:
            parser.error("Expected the archived decoded job 400 workcell")
        export = trimesh.load_scene(export_path, process=False)
    if args.check_annulus or args.annulus_export:
        offsets = np.array([[.015, 0], [-.015, 0], [0, .015], [0, -.015]])
        samples = np.asarray(positions)[:, :, None, :] + offsets
        ring_heights, _ = observe(scene, samples.reshape(-1, 2))
        ring_heights = ring_heights.reshape(samples.shape[:-1])
        center_reference = heights[0]
        ring_reference = ring_heights[0]
        if args.annulus_export:
            export_centers, _ = observe(export, np.vstack(positions))
            heights = export_centers.reshape(heights.shape)
            export_rings, _ = observe(export, samples.reshape(-1, 2))
            ring_heights = export_rings.reshape(samples.shape[:-1])
        writer.writerow(("registration_width_px", "target", "center_error_mm", "ring_max_error_mm",
                         "center_pass", "ring_samples_within_1mm", "five_ray_pass"))
        for i, width in enumerate(["nominal", *widths]):
            for j, site in enumerate(sites):
                center_error = abs(heights[i, j] - center_reference[j]) * 1000
                errors = np.abs(ring_heights[i, j] - ring_reference[j]) * 1000
                ring_error = np.max(errors)
                writer.writerow((width, site, f"{center_error:.6f}", f"{ring_error:.6f}",
                                 int(center_error <= 1.), np.count_nonzero(errors <= 1.),
                                 int(center_error <= 1. and ring_error <= 1.)))
        sys.exit(0)
    if args.check_floor_rays:
        writer.writerow(("registration_width_px", "target", "first_surface", "axis_offset_mm",
                         "inside_target_outer_footprint", "floor_path"))
        for j, site in enumerate(sites):
            transform, geometry = scene.graph[site]
            mesh = scene.geometry[geometry].copy().apply_transform(transform)
            # These source bushings have a convex circular outer flange.
            planes = ConvexHull(mesh.vertices[:, [0, 2]]).equations
            for i, width in enumerate(["nominal", *widths]):
                point = positions[i][j]
                inside = np.max(planes[:, :2] @ point + planes[:, 2]) <= 1e-10
                surface = owners[i, j] or "miss"
                path = ""
                if surface == owners[0, j] and surface.startswith("bin-"):
                    path = "target_bore" if inside else "outside_target"
                writer.writerow((width, site, surface, f"{1000*np.linalg.norm(point-nominal[j]):.6f}",
                                 int(inside), path))
        sys.exit(0)
    if args.compare_export:
        export_heights, export_owners = observe(export, np.vstack(positions))
        export_heights = export_heights.reshape(heights.shape)
        export_owners = export_owners.reshape(owners.shape)
        writer.writerow(("registration_width_px", "target", "source_surface", "export_surface",
                         "source_y_mm", "export_y_mm", "export_minus_source_mm"))
        for i, width in enumerate(["nominal", *widths]):
            for j, site in enumerate(sites):
                a, b = heights[i, j], export_heights[i, j]
                writer.writerow((width, site, owners[i, j] or "miss", export_owners[i, j] or "miss",
                                 f"{1000*a:.6f}" if np.isfinite(a) else "",
                                 f"{1000*b:.6f}" if np.isfinite(b) else "",
                                 f"{1000*(b-a):.6f}" if np.isfinite([a, b]).all() else ""))
        sys.exit(0)
    writer.writerow(("width_px", "target", "source_first_surface", "candidate_first_surface", "height_change_mm"))
    by_width = {width: i for i, width in enumerate(widths, 1)}
    for width in source_views:
        for j, site in enumerate(sites):
            surface, delta = "unavailable", ""
            if width in by_width:
                i = by_width[width]
                surface = owners[i, j] or "miss"
                if np.isfinite(heights[[0, i], j]).all():
                    delta = f"{1000 * (heights[i,j] - heights[0,j]):.6f}"
            writer.writerow((width, site, owners[0,j] or "miss", surface, delta))
