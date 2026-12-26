"""Compare static world geometry through the independent trimesh GLB decoder."""
import hashlib
import io
import json

import numpy as np
import trimesh

from scripts.audit_packed_workcell_layout import audit
from scripts.prepare_complex_workcell_motion import build
from scripts.pack_workcell_bushing_positions import pack


def compare(source, candidate):
    layout = audit(source, candidate)
    scenes = [trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
              for blob in (source, candidate)]
    names = [sorted(scene.graph.nodes_geometry) for scene in scenes]
    if names[0] != names[1] or len(set(names[0])) != len(names[0]):
        raise ValueError("Decoded scene nodes differ")
    rows = []
    for name in names[0]:
        points, faces = [], []
        for scene in scenes:
            transform, geometry = scene.graph[name]
            mesh = scene.geometry[geometry]
            points.append(trimesh.transform_points(mesh.vertices, transform))
            faces.append(np.asarray(mesh.faces))
        if (points[0].shape != points[1].shape or not len(points[0])
                or not np.array_equal(faces[0], faces[1])
                or not all(np.isfinite(p).all() for p in points)):
            raise ValueError("Decoded topology or vertex data differ")
        error = float(np.linalg.norm(points[0] - points[1], axis=1).max())
        limit = 1e-6 if name.startswith("bushing-") else 1e-9
        if error > limit:
            raise ValueError("Decoded world position exceeds limit")
        rows.append(dict(node=name, vertices=len(points[0]), triangles=len(faces[0]),
                         max_world_error_um=error * 1e6))
    targets = [r for r in rows if r["node"].startswith("bushing-")]
    if len(targets) != layout["targets"]:
        raise ValueError("Decoded bushing count differs")
    return dict(schema="daedalus.packed_workcell_decoder.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                decoder="trimesh", decoder_version=trimesh.__version__,
                nodes=len(rows), targets=len(targets),
                triangles=sum(r["triangles"] for r in rows),
                max_world_error_um=max(r["max_world_error_um"] for r in rows), rows=rows,
                scope="Static world geometry decoded with trimesh. Animation playback and "
                      "GRENETA WEB/APP compatibility are unverified.")


if __name__ == "__main__":
    source, _ = build()
    candidate, _ = pack(source)
    print(json.dumps(compare(source, candidate), indent=2, allow_nan=False))
