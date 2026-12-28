"""WEB 388 orthographic face eligibility under the archived material flags."""
from hashlib import sha256
import io
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts.evaluate_app_surface import probe_hits
from scripts.prepare_animated_slide import parse


def visible(mesh, two_sided):
    a, b, c = mesh.triangles.transpose(1, 0, 2)
    front = np.cross(b - a, c - a)[:, 2]
    if not np.all(front > 0):
        raise ValueError("Expected a consistently upward-facing relief")
    sites = list(probe_hits(mesh))
    if len(sites) != 289 or any(not hits for _, _, hits in sites):
        raise ValueError("Incomplete projected coverage")
    return {
        "above": sum(any(two_sided or front[i] > 0 for i, *_ in hits) for _, _, hits in sites),
        "below": sum(any(two_sided or front[i] < 0 for i, *_ in hits) for _, _, hits in sites),
    }


def report(directory):
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/surface-web-388.json"
    refs = json.loads(archive.read_bytes())
    rows = {}
    for key, suffix in (("source", ""), ("returned", "_glb.low")):
        blob = (directory / f"surface-128-512{suffix}.glb").read_bytes()
        if sha256(blob).hexdigest() != refs[key]["sha256"]:
            raise ValueError("Unexpected WEB 388 artifact")
        doc, _ = parse(blob)
        model, = doc["meshes"]
        prim, = model["primitives"]
        material = doc["materials"][prim["material"]]
        sided = material["doubleSided"]
        mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
        rows[key] = dict(doubleSided=sided, faces=len(mesh.faces),
                         actual_flag=visible(mesh, sided), inverted_flag=visible(mesh, not sided))
    return rows


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=2))
