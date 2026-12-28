"""Recheck the seated WEB 339 key with uncapped half-space cuts in millimetres."""
import hashlib
import io
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
KEY_SHA = "ae9b621d54d1b18fc07be1f6ca653a5e62c64b23c882f68924a0cdb26a045dca"


def load(path, expected):
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != expected:
        raise ValueError("Unexpected WEB 339 reference")
    return trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()


def area(mesh, box, offset_um, inset_um):
    lo, hi = box + [0, 0, offset_um / 1000]
    origins = np.repeat([lo + inset_um / 1000, hi - inset_um / 1000], 3, axis=0)
    vertices, faces = mesh.vertices * 1000, mesh.faces
    for origin, normal in zip(origins, np.vstack((np.eye(3), -np.eye(3)))):
        vertices, faces, _ = trimesh.intersections.slice_faces_plane(
            vertices, faces, normal, origin)
        if not len(faces):
            return 0.0
    return float(trimesh.triangles.area(vertices[faces]).sum())


def replay(parts, delivery):
    rows = [json.loads(line) for line in (ROOT / "keyed-hub-web-339-pairs.jsonl").read_text().splitlines()]
    box = load(parts / "key/bundle/visual.glb", KEY_SHA).bounds * 1000
    results = []
    for label, path in (("source", parts / "hub/bundle/visual.glb"), ("optimized", delivery)):
        mesh = load(path, rows[0][label + "_sha256"])
        for row in rows:
            offset = row["key_offset_z_um"]
            value = area(mesh, box, offset, row["key_box_inset_um"])
            if not np.isclose(value, row[label + "_area_mm2"], rtol=0, atol=1e-7):
                raise ValueError(f"Area mismatch at {offset} µm for {label}")
            results.append(dict(hub=label, offset_um=offset, area_mm2=value))
    return results


if __name__ == "__main__":
    print(json.dumps(replay(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
