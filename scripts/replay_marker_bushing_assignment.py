"""Transfer ID 17's measured planar pose change to all source bushing centers."""
import argparse
import csv
import hashlib
import json
import sys
from math import dist
from pathlib import Path

import numpy as np
import trimesh
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

from scripts.marker_range_control import planar_change, transfer_change


def site_offsets(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Expected archived source workcell")
    scene = trimesh.load_scene(path, process=False)

    def center(node):
        transform, geometry = scene.graph[node]
        mesh = scene.geometry[geometry].copy().apply_transform(transform)
        return mesh.bounds.mean(axis=0)[[0, 2]] * 1000

    origin = center("tag17")
    return {f"bushing-{i}-{j}": center(f"bushing-{i}-{j}") - origin
            for i in range(4) for j in range(9)}


def assignments(sites, change):
    for name, (x, z) in sites.items():
        dx, dz, error = transfer_change(change, x, z)
        point = (x+dx, z+dz)
        ranking = sorted((dist(point, center), site) for site, center in sites.items())
        (residual, winner), (second, _) = ranking[:2]
        if second-residual < 1e-8:
            winner = "tie"
        yield name, winner, error, residual


def layout_assignments(sites, change):
    """Compare a complete pattern with every single missing observation."""
    names = list(sites)
    centers = np.asarray(list(sites.values()))
    projected = [center + transfer_change(change, *center)[:2] for center in centers]
    costs = cdist(projected, centers, metric="sqeuclidean")
    for missing in [None, *range(len(names))]:
        available = [i for i in range(len(names)) if i != missing]
        rows, cols = linear_sum_assignment(costs[available])
        source = np.asarray(available)[rows]
        incorrect = [names[i]+"->"+names[j] for i, j in zip(source, cols) if i != j]
        yield ("none" if missing is None else names[missing], len(source), len(incorrect),
               float(np.sqrt(costs[source, cols].mean())), " ".join(incorrect))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    parser.add_argument("--candidate-views", type=Path)
    parser.add_argument("--layout", action="store_true",
                        help="Minimize total squared error with unique target IDs and one missing-site controls")
    args = parser.parse_args()
    directory = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    record = json.loads((directory/"marker-web-402.json").read_text())
    hashes = json.loads((directory/"workcell-web-400-tray-localization.json").read_text())["mesh_sha256"]
    sites = site_offsets(args.workcell, hashes["workcell.glb"])
    candidate = json.loads(args.candidate_views.read_text()) if args.candidate_views else record["restored"]["views"]
    if candidate.keys() != record["mixed"]["views"].keys():
        parser.error("Use all six camera widths from the archived source")
    out = csv.writer(sys.stdout, lineterminator="\n")
    if args.layout:
        out.writerow(("width_px","missing_observation","observations","incorrect","rms_distance_mm","incorrect_pairs"))
        for width, source in record["mixed"]["views"].items():
            change = planar_change(source, candidate[width], int(width))
            if change is None:
                out.writerow((width,"unavailable",0,"","",""))
                continue
            for missing, count, wrong, rms, pairs in layout_assignments(sites, change):
                out.writerow((width, missing, count, wrong, f"{rms:.6f}", pairs))
        sys.exit(0)
    out.writerow(("width_px","intended_site","nearest_site","shift_mm","nearest_distance_mm"))
    for width, source in record["mixed"]["views"].items():
        change = planar_change(source, candidate[width], int(width))
        if change is None:
            for site in sites:
                out.writerow((width, site, "unavailable", "", ""))
        else:
            for site, winner, error, residual in assignments(sites, change):
                out.writerow((width, site, winner, f"{error:.6f}", f"{residual:.6f}"))
