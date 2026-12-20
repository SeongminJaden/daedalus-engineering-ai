"""Compare a vertex offset with and without compensation in the child transforms."""
from hashlib import sha256
from io import BytesIO
import json

import numpy as np
import trimesh

from scripts.check_workcell_parent import CONTROL, active, inspect_document, manifest
from scripts.workcell_ring_proxy import guided_margin_um, vertex_bound_um


def study():
    raw = CONTROL.read_bytes()
    doc = manifest(raw)
    inspect_document(doc)
    origins = active(doc)
    source = trimesh.load_scene(BytesIO(raw), file_type="glb", process=False)
    original, = source.geometry.values()
    pivot = original.bounds.mean(axis=0)
    results = []
    for offset_um, compensate in [(0, False), (500, False), (500, True)]:
        scene = source.copy()
        mesh, = scene.geometry.values()
        offset = np.array([offset_um * 1e-6, 0., 0.])
        mesh.apply_translation(offset)
        if compensate:
            for name in sorted(origins):
                matrix, key = scene.graph.get(frame_to=name, frame_from="cell-origin")
                matrix = matrix.copy()
                matrix[:3, 3] -= offset
                scene.graph.update(frame_to=name, frame_from="cell-origin", matrix=matrix, geometry=key)
        blob = scene.export(file_type="glb", include_normals=False)
        graph = manifest(blob)
        report = inspect_document(graph)
        saved = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False)
        actual = active(graph)
        if actual.keys() != origins.keys() or report["detached_names"]:
            raise ValueError("Unexpected hierarchy change")
        bounds, margins = [], []
        for name in sorted(origins):
            world, key = saved.graph[name]
            delta = world[:3, 3] - origins[name][0]
            local = saved.geometry[key].copy().apply_translation(delta)
            bounds.append(vertex_bound_um(original, local))
            margins.append(guided_margin_um(local, pivot, (0., 0.), 9.6))
        results.append(dict(offset_um=offset_um, compensated=compensate,
                            candidate_sha256=sha256(blob).hexdigest(),
                            max_origin_error_um=report["max_world_origin_error_um"],
                            max_vertex_error_um=max(bounds), minimum_clearance_um=min(margins),
                            blocked=sum(float(v) <= 0 for v in margins), placements=len(bounds)))
    return dict(schema="daedalus.parent_bake.v1", source_sha256=report["source_sha256"],
                pin_radius_mm=9.6, results=results)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
