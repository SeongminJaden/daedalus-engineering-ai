"""Test a largest-connected-patch recovery rule for job 400 tray nodes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

from scripts.audit_mesh_seams import incidence, shell_volumes
from scripts.measure_tray_node_selection import selected_mesh, square_opening


def connected_patches(mesh):
    # Merge exact world coordinates across primitive seams. No proximity weld.
    vertices, inverse = np.unique(mesh.vertices, axis=0, return_inverse=True)
    faces = inverse.reshape(-1)[mesh.faces]
    ends = faces[:, [1, 2, 0]].ravel()
    graph = coo_matrix((np.ones(len(ends)), (faces.ravel(), ends)), shape=(len(vertices), len(vertices)))
    _, labels = connected_components(graph, directed=False)
    face_labels = labels[faces[:, 0]]
    patches = []
    for label in np.unique(face_labels):
        patch_faces = faces[face_labels == label]
        triangles = vertices[patch_faces][:, :, [0, 2]] * 1000
        footprint = unary_union([p for tri in triangles if (p := Polygon(tri)).area > 0])
        patches.append((footprint, patch_faces))
    return vertices, sorted(patches, key=lambda patch: patch[0].area, reverse=True)


def convex_proxy(vertices):
    """Uniform solid hull of the supplied world-space vertices, in GLB metres."""
    hull = trimesh.convex.convex_hull(vertices)
    return dict(volume_mm3=float(hull.volume * 1e9),
                centroid_mm=(hull.center_mass * 1000).tolist())


def inspect(directory):
    evidence = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400-tray-seating.json"
    reference = json.loads(evidence.read_text())
    rows = []
    for asset, filename in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        blob = (directory / filename).read_bytes()
        digest = hashlib.sha256(blob).hexdigest()
        if digest != reference[asset]["sha256"]:
            raise ValueError("Unexpected job 400 geometry")
        for i, center in enumerate((60, 330, 600, 870)):
            mesh, _ = selected_mesh(blob, f"bin-{i}")
            vertices, parts = connected_patches(mesh)
            patches = [footprint for footprint, _ in parts]
            largest, largest_faces = parts[0]
            nominal = box(center-120, -740, center+120, -500)
            rows.append(dict(asset=asset, sha256=digest, node=f"bin-{i}", components=len(patches),
                             largest_opening_mm=square_opening(largest)["side_mm"],
                             whole_opening_mm=square_opening(unary_union(patches))["side_mm"],
                             whole_convex_proxy=convex_proxy(np.unique(mesh.triangles.reshape(-1, 3), axis=0)),
                             largest_convex_proxy=convex_proxy(vertices[np.unique(largest_faces)]),
                             largest_edge_incidence=incidence(largest_faces),
                             largest_shell_volumes=shell_volumes(vertices, largest_faces),
                             largest_inside_mm2=largest.intersection(nominal).area,
                             largest_outside_mm2=largest.difference(nominal).area,
                             uncovered_mm2=nominal.difference(largest).area))
    return dict(job=400, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    print(json.dumps(inspect(parser.parse_args().workcell), indent=2, allow_nan=False))
