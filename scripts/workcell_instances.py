"""Share one bushing mesh across all 36 workcell placements and check the decoded result."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.bushing_inertia_screen import ROOT, ROSTER, screen
from scripts.select_clearance_mesh import minimum_radius


def load(data):
    return trimesh.load_scene(io.BytesIO(data), file_type="glb", process=False)


def build(raw):
    scene = load(raw)
    prototype = "bushing-0-0"
    for name in sorted(ROSTER - {prototype}):
        _, i, j = name.split("-")
        tray, site = int(i), int(j)
        offset = [.27*tray + .07*(site%3), 0., -.07*(site//3)]
        scene.graph.update(frame_to=name, matrix=trimesh.transformations.translation_matrix(offset),
                           geometry=prototype)
        del scene.geometry[name]
    return scene.export(file_type="glb")


def verify(source, candidate, *, placement_limit=0.):
    if set(source.graph.nodes_geometry) != set(candidate.graph.nodes_geometry):
        raise ValueError("Changed node roster")
    rows = []
    for name in sorted(source.graph.nodes_geometry):
        tf, key = candidate.graph[name]
        mesh = candidate.geometry[key].copy()
        mesh.apply_transform(tf)
        original = source.geometry[name]
        if not np.array_equal(original.faces, mesh.faces):
            raise ValueError("Changed triangle layout")
        error = np.linalg.norm(mesh.vertices-original.vertices, axis=1).max()
        if name not in ROSTER:
            if error > placement_limit:
                raise ValueError("Moved unrelated geometry")
            continue
        if key != "bushing-0-0" or error > 1e-7 or screen(mesh)["solid"] is None:
            raise ValueError("Invalid instance, placement or solid")
        center = original.bounds.mean(axis=0)[[0, 2]]
        def gap(part):
            return 1e6*(minimum_radius(part.triangles[:, :, [0, 2]]-center)-.00998)
        rows.append(dict(name=name, max_vertex_shift_um=float(error*1e6),
                         source_gap_um=gap(original), instanced_gap_um=gap(mesh)))
    return rows


def study():
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    ref = json.loads((ROOT/"workcell-web-400.json").read_bytes())["geometry"]
    if sha256(raw).hexdigest() != ref["source"]["sha256"]:
        raise ValueError("Workcell digest changed")
    source = load(raw)
    blob = build(raw)
    decoded = load(blob)
    rows = verify(source, decoded)
    return blob, dict(schema="daedalus.workcell_instances.v1", stage="offline control",
                      source_sha256=sha256(raw).hexdigest(), sha256=sha256(blob).hexdigest(),
                      source_bytes=len(raw), reserialized_bytes=len(source.export(file_type="glb")),
                      instanced_bytes=len(blob), unique_meshes=len(decoded.geometry),
                      mesh_nodes=len(decoded.graph.nodes_geometry), pin_diameter_mm=19.96, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    blob, result = study()
    if args.output:
        with args.output.open("xb") as stream:
            stream.write(blob)
    print(json.dumps(result, indent=2, allow_nan=False))
