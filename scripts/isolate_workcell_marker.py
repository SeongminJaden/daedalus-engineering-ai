"""Extract the workcell marker and support with or without support vertex colours."""
import argparse
import hashlib
import io
from pathlib import Path

import numpy as np
import trimesh


def extract(path, vertex_colour=True):
    scene = trimesh.load_scene(path, process=False)
    subset = trimesh.Scene()
    for name in ("plate", "tag17"):
        transform, geometry = scene.graph[name]
        part = scene.geometry[geometry].copy()
        if name == "plate" and not vertex_colour:
            part.visual = trimesh.visual.ColorVisuals(mesh=part)
        subset.add_geometry(part, geom_name=name, node_name=name, transform=transform)
    blob = subset.export(file_type="glb")
    saved = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    for name in ("plate", "tag17"):
        before, after = scene.geometry[name], saved.geometry[name]
        for attr in ("vertices", "faces"):
            np.testing.assert_array_equal(getattr(before, attr), getattr(after, attr))
        np.testing.assert_allclose(saved.graph[name][0], scene.graph[name][0])
    src, dst = (s.geometry["tag17"].visual for s in (scene, saved))
    np.testing.assert_array_equal(src.uv, dst.uv)
    np.testing.assert_array_equal(src.material.baseColorTexture, dst.material.baseColorTexture)
    if (saved.geometry["plate"].visual.kind == "vertex") != vertex_colour:
        raise ValueError("Unexpected support colour encoding")
    return blob


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--plain", action="store_true")
    args = parser.parse_args()
    data = extract(args.workcell, not args.plain)
    args.output.write_bytes(data)
    print(hashlib.sha256(data).hexdigest(), len(data))
