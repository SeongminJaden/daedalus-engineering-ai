"""Localize one displaced bore after vertex and triangle reordering in a GLB."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.check_workcell_parent import CONTROL, active, inspect_document, manifest
from scripts.workcell_ring_proxy import guided_margin_um

TARGET = "bushing-1-7"


def variant(source, target, shift_um, reorder):
    scene = source.copy()
    matrix, key = scene.graph.get(frame_to=target, frame_from="cell-origin")
    original = scene.geometry[key]
    vertices = original.vertices.copy()
    vertices[:, 0] += shift_um * 1e-6
    faces = original.faces.copy()
    if reorder:
        vertices = vertices[::-1]
        faces = len(vertices) - 1 - faces[::-1]
    scene.geometry["isolated"] = trimesh.Trimesh(vertices, faces, process=False)
    scene.graph.update(frame_to=target, frame_from="cell-origin", matrix=matrix, geometry="isolated")
    return scene.export(file_type="glb", include_normals=False)


def measure(blob, origins, pivot):
    doc = manifest(blob)
    report = inspect_document(doc)
    if active(doc).keys() != origins.keys() or report["detached_names"]:
        raise ValueError("Unexpected placement set")
    saved = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
    margins = {}
    for name in sorted(origins):
        world, key = saved.graph[name]
        delta = world[:3, 3] - origins[name][0]
        margin = guided_margin_um(saved.geometry[key], pivot - delta, (0., 0.), 9.6)
        if not np.isfinite(margin):
            raise ValueError("Invalid clearance")
        margins[name] = float(margin)
    return margins, report


def study():
    raw = CONTROL.read_bytes()
    origins = active(manifest(raw))
    source = trimesh.load_scene(BytesIO(raw), file_type="glb", process=False)
    original, = source.geometry.values()
    pivot = original.bounds.mean(axis=0)
    reference, base = measure(raw, origins, pivot)
    results = []
    for shift, reorder in [(0, True), (500, False), (500, True)]:
        blob = variant(source, TARGET, shift, reorder)
        margins, report = measure(blob, origins, pivot)
        results.append(dict(shift_um=shift, reordered=reorder, candidate_sha256=sha256(blob).hexdigest(),
                            mesh_references=report["mesh_references"],
                            max_origin_error_um=report["max_world_origin_error_um"],
                            blocked=[name for name, value in margins.items() if value <= 0],
                            target_clearance_um=margins[TARGET],
                            mean_clearance_um=float(np.mean(list(margins.values()))),
                            max_other_change_um=max(abs(v-reference[k]) for k, v in margins.items() if k != TARGET)))
    return dict(schema="daedalus.parent_isolation.v1", source_sha256=base["source_sha256"],
                placements=len(reference), target=TARGET, pin_radius_mm=9.6, results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
