"""What geometry would follow an exact-name tray-floor node transform in job 400?"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import trimesh

from scripts.audit_mesh_seams import incidence, shell_volumes
from scripts.prepare_animated_slide import encode, parse


PROJECTIONS = {"xz": (0, 2), "xy": (0, 1), "yz": (1, 2)}


def selected_mesh(blob, name):
    doc, binary = parse(blob)
    scene = doc["scenes"][doc.get("scene", 0)]
    nodes = doc["nodes"]
    parents = {}
    stack = [(root, None) for root in scene["nodes"]]
    while stack:
        index, parent = stack.pop()
        if index in parents:
            raise ValueError("Active scene contains a cycle or a shared node")
        parents[index] = parent
        stack.extend((child, index) for child in nodes[index].get("children", []))
    matches = [i for i in parents if nodes[i].get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"Expected one active node named {name!r}; found {len(matches)}")
    selected = matches[0]
    stack = [selected]
    primitives = 0
    while stack:
        node = nodes[stack.pop()]
        stack.extend(node.get("children", []))
        if "mesh" in node:
            primitives += len(doc["meshes"][node["mesh"]]["primitives"])
    if not primitives:
        raise ValueError(f"No mesh primitives selected by {name!r}")
    # Keep every transform from the root to the selected subtree. Ancestor
    # meshes and siblings do not follow a transform applied to the selected node.
    child = selected
    while (parent := parents[child]) is not None:
        nodes[parent].pop("mesh", None)
        nodes[parent]["children"] = [child]
        child = parent
    scene["nodes"] = [child]
    mesh = trimesh.load_scene(io.BytesIO(encode(doc, binary)), file_type="glb", process=False).to_mesh()
    return mesh, primitives


def selected_footprint(blob, name, plane="xz", *, shells=False):
    mesh, primitives = selected_mesh(blob, name)
    triangles = mesh.triangles[:, :, PROJECTIONS[plane]] * 1000
    projected = unary_union([p for tri in triangles if (p := Polygon(tri)).area > 0])
    if projected.is_empty and plane == "xz":
        raise ValueError(f"No nonzero projected area for {name!r}")
    stats = dict(node=name, primitives=primitives, triangles=len(triangles), bounds_m=mesh.bounds.tolist())
    if shells:
        vertices, inverse = np.unique(mesh.vertices, axis=0, return_inverse=True)
        faces = inverse.reshape(-1)[mesh.faces]
        stats["edge_incidence"] = incidence(faces)
        stats["shell_volumes"] = shell_volumes(vertices, faces)
    return projected, stats


def square_opening(footprint):
    """Minimum square enclosing the XZ projection under yaw and translation."""
    from scipy.optimize import brentq

    hull = np.asarray(footprint.convex_hull.exterior.coords)
    points = hull[:-1] - hull[0]
    edges = np.diff(hull, axis=0)
    # Support vertices change when a caliper is parallel to a hull edge.
    turns = np.unique(np.r_[0., np.arctan2(edges[:, 1], edges[:, 0]) % (np.pi / 2), np.pi / 2])

    def spans(theta):
        c, s = np.cos(theta), np.sin(theta)
        return np.ptp(points @ np.array([[c, -s], [s, c]]), axis=0)

    def difference(theta):
        u, v = spans(theta)
        return u - v

    candidates = list(turns)
    for a, b in zip(turns, turns[1:]):
        # Between changes each span is a positive sinusoid and thus concave.
        # The larger span can attain a new minimum only where the two cross.
        if difference(a) * difference(b) < 0:
            candidates.append(brentq(difference, a, b))
    side, theta = min((float(max(spans(t))), t) for t in candidates)
    return dict(side_mm=side, yaw_deg=float(np.rad2deg(theta)), aligned_side_mm=float(max(spans(0))))


def compare_control(source, returned, plane="xz", opening=False, name="bin-3", *, shells=False):
    if opening and plane != "xz":
        raise ValueError("The vertical passage calculation requires the XZ plane")
    records = []
    projections = []
    for path in (source, returned):
        blob = path.read_bytes()
        area, stats = selected_footprint(blob, name, plane, shells=shells)
        if opening:
            stats["square_opening"] = square_opening(area)
        projections.append(area)
        records.append(dict(sha256=hashlib.sha256(blob).hexdigest(), **stats))
    before, after = projections
    return dict(projection=plane, source=records[0], candidate=records[1], common_mm2=before.intersection(after).area,
                gained_mm2=after.difference(before).area, lost_mm2=before.difference(after).area)


def inspect(path, expected):
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected:
        raise ValueError("Unexpected workcell GLB")
    trays = []
    for index, center in enumerate((60, 330, 600, 870)):
        projected, stats = selected_footprint(blob, f"bin-{index}")
        window = box(center - 120, -740, center + 120, -500)
        overlap = projected.intersection(window).area
        outside = projected.difference(window).area
        np.testing.assert_allclose(overlap + outside, projected.area, atol=1e-6, rtol=0)
        trays.append(dict(**stats, inside_mm2=overlap, outside_mm2=outside,
                          nominal_uncovered_mm2=window.area-overlap))
    return dict(sha256=digest, trays=trays)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", help="Archived job 400 directory")
    parser.add_argument("--compare-floor", type=Path, nargs=2, metavar=("SOURCE", "CANDIDATE"),
                        help="Compare a named floor in a paired control or retest")
    parser.add_argument("--projection", choices=PROJECTIONS, help="World plane for --compare-floor (default: xz)")
    parser.add_argument("--square-opening", action="store_true", help="Minimum square aperture for vertical passage, with free yaw and translation")
    parser.add_argument("--shells", action="store_true", help="Audit all triangles selected by the named node in both GLBs")
    parser.add_argument("--floor-node", choices=[f"bin-{i}" for i in range(4)],
                        help="Floor to compare (default: bin-3)")
    args = parser.parse_args()
    if args.shells and not args.compare_floor:
        parser.error("--shells requires --compare-floor SOURCE CANDIDATE")
    if args.floor_node and not args.compare_floor:
        parser.error("--floor-node requires --compare-floor")
    if args.square_opening and (not args.compare_floor or args.projection not in (None, "xz")):
        parser.error("--square-opening requires --compare-floor in the XZ plane")
    if args.projection and not args.compare_floor:
        parser.error("--projection requires --compare-floor")
    if args.compare_floor and args.directory is None:
        print(json.dumps(compare_control(*args.compare_floor, plane=args.projection or "xz", opening=args.square_opening,
                                        name=args.floor_node or "bin-3", shells=args.shells), indent=2, allow_nan=False))
        raise SystemExit(0)
    if args.directory is None or args.compare_floor:
        parser.error("Choose a job directory or --compare-floor SOURCE CANDIDATE")
    directory = args.directory
    ref = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai" /
                      "workcell-web-400-tray-seating.json").read_text())
    result = {key: inspect(directory / filename, ref[key]["sha256"]) for key, filename in
              (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"))}
    print(json.dumps(dict(job=400, **result), indent=2, allow_nan=False))
