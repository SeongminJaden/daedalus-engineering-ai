"""Screen one static bushing's seating on its authored rectangular bin floor."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import ConvexHull

from scripts.compare_complex_camera_pair import source_bytes
from scripts.prepare_animated_slide import parse, encode

SOURCE = "complex-workcell-002.glb"
BUSHING, SUPPORT = "bushing-0-0", "bin-0"


def mesh_at(scene, name):
    matches = [n for n in scene.graph.nodes_geometry if n == name]
    if len(matches) != 1:
        raise ValueError("Missing or ambiguous node: " + name)
    transform, geom = scene.graph[name]
    mesh = scene.geometry[geom].copy()
    mesh.apply_transform(transform)
    if not len(mesh.faces) or len(mesh.faces) > 100_000 or not np.isfinite(mesh.vertices).all():
        raise ValueError("Invalid or excessive mesh: " + name)
    return mesh


def clipped_polygon(triangle, lo, hi):
    """Clip a triangle to an axis-aligned rectangle in XZ."""
    polygon = [p.copy() for p in np.asarray(triangle, float)]
    for axis, bound, sign in ((0, lo[0], 1), (0, hi[0], -1),
                              (1, lo[1], 1), (1, hi[1], -1)):
        if not polygon:
            return []
        clipped = []
        for a, b in zip(polygon, polygon[1:] + polygon[:1]):
            da, db = sign*(a[axis]-bound), sign*(b[axis]-bound)
            if da >= 0:
                clipped.append(a)
            if (da < 0) != (db < 0):
                clipped.append(a + (b-a)*da/(da-db))
        polygon = clipped
    return polygon


def clipped_area(triangle, lo, hi):
    """Area of a triangle clipped to an axis-aligned rectangle in XZ."""
    polygon = clipped_polygon(triangle, lo, hi)
    if len(polygon) < 3:
        return 0.
    p = np.asarray(polygon)
    return float(abs(np.dot(p[:, 0], np.roll(p[:, 1], -1))
                     - np.dot(p[:, 1], np.roll(p[:, 0], -1)))/2)


def inspect(blob, tolerance_mm):
    if (type(tolerance_mm) not in (int, float) or not np.isfinite(tolerance_mm)
            or tolerance_mm < 0 or len(blob) > 256*1024*1024):
        raise ValueError("Invalid tolerance or GLB size")
    doc, _ = parse(blob)
    if doc.get("animations"):
        raise ValueError("Static support screen does not evaluate animation")
    for name in (BUSHING, SUPPORT):
        if sum(node.get("name") == name for node in doc["nodes"]) != 1:
            raise ValueError("Missing or duplicate registered node: " + name)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    floor, part = mesh_at(scene, SUPPORT), mesh_at(scene, BUSHING)
    closed_part = part.copy()
    closed_part.merge_vertices()
    if not closed_part.is_watertight or not closed_part.is_winding_consistent:
        raise ValueError("Bushing closure or winding unresolved")
    box = floor.copy()
    box.merge_vertices()
    lo, hi = box.bounds
    # Require the authored axis-aligned solid box before using its top footprint.
    corners = np.array([[x, y, z] for x in (lo[0], hi[0])
                        for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    if (len(box.vertices) != 8 or len(box.faces) != 12 or not box.is_watertight
            or not np.allclose(np.sort(box.vertices, axis=0), np.sort(corners, axis=0), atol=1e-9, rtol=0)
            or not np.isclose(abs(box.volume), np.prod(hi-lo), rtol=1e-6, atol=1e-15)):
        raise ValueError("Support is not the registered axis-aligned box")
    bottom = part.bounds[0, 1]
    mask = ((np.max(np.abs(part.triangles[:, :, 1]-bottom), axis=1) <= 1e-8)
            & (part.face_normals[:, 1] < -1+1e-6))
    triangles = part.triangles[mask][:, :, [0, 2]]
    if not len(triangles):
        raise ValueError("No downward horizontal bottom faces")
    u, v = triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]
    area = float(np.sum(np.abs(u[:, 0]*v[:, 1]-u[:, 1]*v[:, 0]))/2)
    overlap = sum(clipped_area(t, lo[[0, 2]], hi[[0, 2]]) for t in triangles)
    if area <= 0 or overlap > area + 1e-12:
        raise ValueError("Invalid projected bottom area")
    gap = float((bottom-hi[1])*1000)
    if abs(gap) > tolerance_mm:
        state = "floating" if gap > 0 else "penetrating"
    else:
        state = ("unsupported" if overlap <= 1e-15 else
                 "partial_seat" if overlap < area*(1-1e-8) else "seated")
    margin = None
    if abs(gap) <= tolerance_mm and overlap > 1e-15:
        if closed_part.volume <= 0:
            raise ValueError("Bushing signed volume unresolved")
        points = [p for t in triangles for p in clipped_polygon(t, lo[[0, 2]], hi[[0, 2]])]
        hull = ConvexHull(np.unique(points, axis=0))
        center = closed_part.center_mass[[0, 2]]
        margin = float(-np.max(hull.equations[:, :2] @ center + hull.equations[:, 2])*1000)
    return dict(signed_gap_mm=gap, state=state, bottom_area_mm2=area*1e6,
                footprint_overlap_mm2=overlap*1e6,
                projected_com_support_margin_mm=margin,
                supported_fraction=min(1., overlap/area) if abs(gap) <= tolerance_mm else 0.)


def compare(candidate, tolerance_mm=.01):
    source = source_bytes(SOURCE)
    a, b = inspect(source, tolerance_mm), inspect(candidate, tolerance_mm)
    return dict(schema="daedalus.workcell_bushing_support.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                nodes=[BUSHING, SUPPORT], tolerance_mm=tolerance_mm, source=a, candidate=b,
                supported_fraction_change=b["supported_fraction"]-a["supported_fraction"],
                service_provenance_verified=False,
                scope="Horizontal downward bottom faces clipped to a static box top. "
                      "Signed COM margin uses the convex hull of contact footprints under gravity. "
                      "No contact pressure, fastening, friction or dynamic stability is established.")


def shifted(delta):
    doc, binary = parse(source_bytes(SOURCE))
    node, = [n for n in doc["nodes"] if n.get("name") == BUSHING]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
        raise ValueError("Expected identity bushing root")
    node["translation"] = delta
    return encode(doc, binary)


def controls():
    return dict(schema="daedalus.workcell_bushing_support_controls.v1", synthetic=True,
                cases={name: compare(blob) for name, blob in (
                    ("identity", source_bytes(SOURCE)), ("floating", shifted([0, .0005, 0])),
                    ("penetrating", shifted([0, -.0005, 0])), ("edge", shifted([-.04, 0, 0])),
                    ("overhang", shifted([-.06, 0, 0])))})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    if args.candidate and args.candidate.stat().st_size > 256*1024*1024:
        p.error("Candidate exceeds local size limit")
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
