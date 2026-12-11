"""Audit coplanar opposing faces at the four job 400 tray seats (Shapely 2.1.2)."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
import trimesh


def inspect(path, expected):
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != expected:
        raise ValueError("Unexpected workcell GLB")
    scene = trimesh.load_scene(path, process=False)
    deck, = [mesh for mesh in scene.dump() if mesh.metadata.get("name") == "bench"]
    height = deck.bounds[1, 1]
    mesh = scene.to_mesh()
    on_plane = np.all(mesh.triangles[:, :, 1] == height, axis=1)
    patches = []
    for sign in (1, -1):
        faces = mesh.triangles[on_plane & (sign * mesh.face_normals[:, 1] > .999999)]
        patches.append(unary_union([Polygon(face[:, [0, 2]] * 1000) for face in faces]))
    trays = []
    for x in (60, 330, 600, 870):
        window = box(x - 120, -740, x + 120, -500)
        up, down = (window.intersection(p) for p in patches)
        paired = up.intersection(down)
        # Inclusion-exclusion cross-check after clipping each union independently.
        np.testing.assert_allclose(paired.area, up.area + down.area - up.union(down).area, atol=1e-7, rtol=0)
        trays.append(dict(center_x_mm=x, up_mm2=up.area, down_mm2=down.area,
                          opposite_face_overlap_mm2=paired.area, footprint_mm2=window.area))
    return dict(sha256=digest, seat_y_mm=1000 * height, trays=trays)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai" /
                            "workcell-web-400-cable-distance.json").read_text())
    result = {key: inspect(directory / filename, reference[key]["sha256"]) for key, filename in
              (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"))}
    print(json.dumps(dict(job=400, **result), indent=2, allow_nan=False))
