"""Compare registered bushing clearances at three source-depth planes."""
import argparse
import io
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_complex_workcell_bore_resolution import bore_radius
from scripts.compare_workcell_bore_returns import REFERENCE, REFERENCE_SHA, ROOT, SOURCE_NAME, digest
from scripts.prepare_animated_slide import encode, parse

FRACTIONS = (.25, .5, .75)


def radius_at(mesh, center, y):
    segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, y, 0])
    if segments is None or not len(segments):
        raise ValueError("No section at source depth")
    return bore_radius(segments, center)


@lru_cache(maxsize=1)
def reference():
    from scripts.check_complex_workcell_bore_resolution import PINS
    source = (ROOT / SOURCE_NAME).read_bytes()
    if digest(source) != PINS[SOURCE_NAME] or digest(REFERENCE.read_bytes()) != REFERENCE_SHA:
        raise ValueError("Changed source reference")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    rows = []
    for record in next(r for r in json.loads(REFERENCE.read_bytes())["cases"] if r["file"] == SOURCE_NAME)["bushings"]:
        transform, geom = scene.graph[record["name"]]
        if not np.allclose(transform, np.eye(4), rtol=0, atol=1e-12):
            raise ValueError("Unexpected source transform")
        mesh = scene.geometry[geom]
        center = np.array(record["center_xz_m"])
        for fraction in FRACTIONS:
            y = float(mesh.bounds[0, 1] + fraction * (mesh.bounds[1, 1]-mesh.bounds[0, 1]))
            rows.append(dict(node=record["name"], fraction=fraction, y_m=y, center_xz_m=center.tolist(),
                             clearance_um=(radius_at(mesh, center, y)-.00998)*1e6))
    return digest(source), rows


def compare(candidate, tolerance_um):
    if not np.isfinite(tolerance_um) or tolerance_um < 0:
        raise ValueError("Expected finite nonnegative tolerance")
    sha, refs = reference()
    scene = trimesh.load_scene(io.BytesIO(candidate), file_type="glb", process=False)
    nodes = set(scene.graph.nodes_geometry)
    rows = []
    for ref in refs:
        row = dict(**ref, supplied_clearance_um=None, delta_um=None, status="missing_node")
        if ref["node"] in nodes:
            transform, geom = scene.graph[ref["node"]]
            mesh = scene.geometry[geom].copy()
            mesh.apply_transform(transform)
            try:
                clearance = (radius_at(mesh, np.array(ref["center_xz_m"]), ref["y_m"])-.00998)*1e6
            except ValueError:
                row["status"] = "unresolved_section"
            else:
                delta = clearance-ref["clearance_um"]
                row.update(supplied_clearance_um=clearance, delta_um=delta,
                           status="within_screen" if abs(delta) <= tolerance_um else "outside_screen")
        rows.append(row)
    return dict(schema="daedalus.workcell_bore_depth.v1", source_sha256=sha,
                supplied_sha256=digest(candidate), tolerance_um=tolerance_um, rows=rows,
                scope="Three fixed source-depth sections per named bushing. This finite screen "
                      "does not certify clearance between sections, tilted pins or physical fits.")


def counter_taper_control():
    """Change the two inner end rings oppositely, preserving the middle section."""
    source = (ROOT / SOURCE_NAME).read_bytes()
    doc, binary = parse(source)
    node = next(n for n in doc["nodes"] if n.get("name") == "bushing-0-0")
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    accessor = doc["accessors"][primitive["attributes"]["POSITION"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    if accessor["componentType"] != 5126 or "byteStride" in view:
        raise ValueError("Unsupported position accessor")
    data = bytearray(binary)
    vertices = np.frombuffer(data, dtype="<f4", count=accessor["count"]*3,
                             offset=view.get("byteOffset", 0)+accessor.get("byteOffset", 0)).reshape(-1, 3)
    center = (vertices.min(axis=0)+vertices.max(axis=0))/2
    radial = vertices[:, [0, 2]]-center[[0, 2]]
    radii = np.linalg.norm(radial, axis=1)
    inner = (radii > .0098) & (radii < .0102)
    offset = np.where(vertices[:, 1] < center[1], .00003, -.00003)
    vertices[np.ix_(inner, [0, 2])] += radial[inner] * (offset[inner]/radii[inner])[:, None]
    accessor["min"], accessor["max"] = vertices.min(axis=0).tolist(), vertices.max(axis=0).tolist()
    return encode(doc, bytes(data))


def control_audit():
    source = (ROOT / SOURCE_NAME).read_bytes()
    candidate = counter_taper_control()
    result = compare(candidate, 1.)
    rows = [r for r in result["rows"] if r["node"] == "bushing-0-0"]
    return dict(schema="daedalus.web_bore_depth_control.v1", source_sha256=digest(source),
                control_sha256=digest(candidate), tolerance_um=1., target="bushing-0-0",
                target_sections=rows, other_sections_within_screen=sum(
                    r["status"] == "within_screen" for r in result["rows"] if r["node"] != "bushing-0-0"),
                scope="Synthetic opposite inner-ring radius changes. The mid-plane alone misses "
                      "the depth-dependent change. No service output or physical fit is assessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--tolerance-um", type=float, default=1.)
    parser.add_argument("--control", action="store_true")
    args = parser.parse_args()
    if args.control:
        if args.candidate or args.tolerance_um != 1.:
            parser.error("Control uses its registered source and 1 µm tolerance")
        print(json.dumps(control_audit(), indent=2, allow_nan=False))
        raise SystemExit(0)
    blob = args.candidate.read_bytes() if args.candidate else (ROOT / SOURCE_NAME).read_bytes()
    print(json.dumps(compare(blob, args.tolerance_um), indent=2, allow_nan=False))
