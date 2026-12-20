"""Register disconnected bushings from a single locally rebased triangle mesh."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.check_workcell_parent import CONTROL, active, inspect_document, manifest
from scripts.workcell_parent_isolation import TARGET, variant
from scripts.workcell_parent_registration import associate
from scripts.workcell_ring_proxy import guided_margin_um


def components(mesh, reference):
    if not mesh.is_watertight or not mesh.is_winding_consistent:
        raise ValueError("Open or inconsistent surface")
    parts = mesh.split(only_watertight=False, repair=False)
    if any(not p.is_volume or p.euler_number != 0 for p in parts):
        raise ValueError("Expected closed single-bore components")
    matches = associate(reference, [p.bounds.mean(axis=0) for p in parts])
    return {name: parts[i] for name, i in matches.items()}


def merge(scene):
    parts = []
    for node in sorted(scene.graph.nodes_geometry, reverse=True):
        matrix, key = scene.graph.get(frame_to=node, frame_from="cell-origin")
        parts.append(scene.geometry[key].copy().apply_transform(matrix))
    return trimesh.util.concatenate(parts)


def fixture():
    raw = CONTROL.read_bytes()
    doc = manifest(raw)
    base = inspect_document(doc)
    source = trimesh.load_scene(BytesIO(raw), file_type="glb", process=False)
    original, = source.geometry.values()
    origin = source.graph["cell-origin"][0][:3, 3]
    reference = {name: original.bounds.mean(axis=0) + (t-origin) for name, (t, _, _) in active(doc).items()}
    return base, source, reference


def study():
    base, source, reference = fixture()
    results = []
    for offset in (0, 500):
        scene = trimesh.load_scene(BytesIO(variant(source, TARGET, offset, True)), file_type="glb", process=False)
        blob = merge(scene).export(file_type="glb", include_normals=False)
        mesh = trimesh.load_mesh(BytesIO(blob), file_type="glb", process=False)
        parts = components(mesh, reference)
        margins = {name: float(guided_margin_um(part, reference[name], (0., 0.), 9.6))
                   for name, part in parts.items()}
        results.append(dict(shift_um=offset, candidate_sha256=sha256(blob).hexdigest(), bytes=len(blob),
                            triangles=len(mesh.faces), registered=len(parts),
                            blocked=sorted(k for k, v in margins.items() if v <= 0),
                            minimum_clearance_um=min(margins.values()),
                            target_clearance_um=margins[TARGET]))
    return dict(schema="daedalus.parent_merged.v1", source_sha256=base["source_sha256"],
                pin_radius_mm=9.6, results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
