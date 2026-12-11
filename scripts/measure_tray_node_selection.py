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

from scripts.prepare_animated_slide import encode, parse


def inspect(path, expected):
    blob = path.read_bytes()
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected:
        raise ValueError("Unexpected workcell GLB")
    doc, binary = parse(blob)
    scene = doc["scenes"][doc.get("scene", 0)]
    roots = set(scene["nodes"])
    trays = []
    for index, center in enumerate((60, 330, 600, 870)):
        name = f"bin-{index}"
        node, = [i for i in roots if doc["nodes"][i].get("name") == name]
        scene["nodes"] = [node]
        mesh = trimesh.load_scene(io.BytesIO(encode(doc, binary)), file_type="glb", process=False).to_mesh()
        # A vertical translation carries all primitives belonging to the raw root.
        xz = mesh.triangles[:, :, [0, 2]] * 1000
        projected = unary_union([p for tri in xz if (p := Polygon(tri)).area > 0])
        window = box(center - 120, -740, center + 120, -500)
        overlap = projected.intersection(window).area
        outside = projected.difference(window).area
        np.testing.assert_allclose(overlap + outside, projected.area, atol=1e-6, rtol=0)
        trays.append(dict(node=name, primitives=len(doc["meshes"][doc["nodes"][node]["mesh"]]["primitives"]),
                          triangles=len(xz), bounds_m=mesh.bounds.tolist(), inside_mm2=overlap,
                          outside_mm2=outside, nominal_uncovered_mm2=window.area-overlap))
    return dict(sha256=digest, trays=trays)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    ref = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai" /
                      "workcell-web-400-tray-seating.json").read_text())
    result = {key: inspect(directory / filename, ref[key]["sha256"]) for key, filename in
              (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"))}
    print(json.dumps(dict(job=400, **result), indent=2, allow_nan=False))
