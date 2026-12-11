"""Compare instanced and baked handed fingers on a stepped gripper aperture."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import parse


def jaw():
    # An L-shaped section in the X/Z plane, extruded 12 mm along Y.
    profile = np.array([[-3, 0], [3, 0], [3, 30], [10, 30], [10, 40], [-3, 40]])
    vertices = [[x, y, z] for y in (-6, 6) for x, z in profile]
    cap = [(0, 1, 2), (0, 2, 5), (2, 3, 4), (2, 4, 5)]
    faces = list(cap) + [(c+6, b+6, a+6) for a, b, c in cap]
    for a in range(6):
        b = (a + 1) % 6
        faces.extend([(a, a+6, b+6), (a, b+6, b)])
    return trimesh.Trimesh(np.asarray(vertices) / 1000, faces, process=False)


def build(mode):
    finger = jaw()
    scene = trimesh.Scene()
    left = trimesh.transformations.translation_matrix([-.025, 0, 0])
    right = trimesh.transformations.translation_matrix([.025, 0, 0])
    scene.add_geometry(finger, node_name="left", geom_name="jaw", transform=left)
    if mode == "baked":
        mirrored = finger.copy()
        mirrored.apply_transform(np.diag([-1., 1., 1., 1.]))
        scene.add_geometry(mirrored, node_name="right", geom_name="right_jaw", transform=right)
    else:
        if mode == "mirrored":
            right[0, 0] = -1
        elif mode != "unmirrored":
            raise ValueError("Unknown fixture mode")
        scene.graph.update(frame_to="right", geometry="jaw", matrix=right)
    return scene.export(file_type="glb")


def contact_pads(mesh, tolerance_m=1e-7):
    """Measure coincident YZ support for a flat workpiece between the jaws."""
    from shapely.geometry import Polygon
    from shapely.ops import unary_union

    tri = mesh.triangles
    x_coords = tri[:, :, 0]
    if np.any((x_coords.min(axis=1) <= 0) & (x_coords.max(axis=1) >= 0)):
        raise ValueError("A triangle intersects the fixture centre plane")
    patches = []
    planes = []
    for left in (True, False):
        side = x_coords[:, 0] < 0 if left else x_coords[:, 0] > 0
        if not side.any():
            raise ValueError("Expected jaw triangles on both sides of the fixture origin")
        x = tri[side, :, 0]
        plane = x.max() if left else x.min()
        on_plane = side & np.all(np.abs(tri[:, :, 0] - plane) <= tolerance_m, axis=1)
        inward = (1 if left else -1) * mesh.face_normals[:, 0] > 1 - 1e-8
        polygons = [Polygon(face[:, 1:] * 1000) for face in tri[on_plane & inward]]
        patches.append(unary_union(polygons))
        planes.append(float(plane))
    overlap = patches[0].intersection(patches[1])
    return dict(plane_tolerance_m=tolerance_m, gap_mm=1000 * (planes[1] - planes[0]),
                inward_face_area_mm2=[p.area for p in patches], opposed_area_mm2=overlap.area,
                opposed_yz_bounds_mm=list(overlap.bounds) if not overlap.is_empty else None)


def measure(blob, pads=False):
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
    gaps = {}
    for label, z in (("stem", .015), ("tip", .035)):
        section = mesh.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
        if section is None:
            raise ValueError(f"Missing {label} section")
        loops = [section.vertices[edge.points] for edge in section.entities]
        if len(loops) != 2 or any(not np.array_equal(p[0], p[-1]) for p in loops):
            raise ValueError(f"Expected two closed {label} sections")
        left, right = sorted(loops, key=lambda p: p[:, 0].min())
        gaps[label] = float(1000 * (right[:, 0].min() - left[:, 0].max()))
    result = dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                mesh_definitions=len(parse(blob)[0]["meshes"]), faces=len(mesh.faces), gap_mm=gaps)
    if pads:
        result["contact_pads"] = contact_pads(mesh)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--output", type=Path)
    group.add_argument("--measure", type=Path)
    parser.add_argument("--pads", action="store_true", help="Measure overlap of the inward-facing jaw support planes")
    args = parser.parse_args()
    if args.measure:
        print(json.dumps(measure(args.measure.read_bytes(), args.pads), indent=2))
    else:
        args.output.mkdir(parents=True, exist_ok=True)
        records = {}
        for mode in ("mirrored", "baked", "unmirrored"):
            blob = build(mode)
            records[mode] = measure(blob, args.pads)
            (args.output / (mode + ".glb")).write_bytes(blob)
        print(json.dumps(records, indent=2))
