"""Generate a textured synthetic height field for controlled APP load studies."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh


def make_surface(cells, pixels):
    axis = np.linspace(0, 1, cells + 1, dtype=np.float32)
    x, y = np.meshgrid(axis, axis)
    z = .005 * np.sin(8 * np.pi * x) * np.cos(6 * np.pi * y)
    vertices = np.column_stack((x.ravel(), y.ravel(), z.ravel()))
    base = np.arange(vertices.shape[0], dtype=np.uint32).reshape(x.shape)[:-1, :-1].ravel()
    upper = base + cells + 1
    faces = np.vstack((np.column_stack((base, base + 1, upper + 1)),
                       np.column_stack((base, upper + 1, upper))))
    row = np.arange(pixels, dtype=np.uint32)
    rgb = np.empty((pixels, pixels, 3), dtype=np.uint8)
    rgb[:, :, 0] = row * 255 // (pixels - 1)
    rgb[:, :, 1] = (row * 255 // (pixels - 1))[:, None]
    rgb[:, :, 2] = ((row // 8 + (row // 8)[:, None]) % 2) * 255
    visual = trimesh.visual.texture.TextureVisuals(uv=vertices[:, :2], image=Image.fromarray(rgb))
    return trimesh.Trimesh(vertices=vertices, faces=faces, visual=visual, process=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cells", type=int, choices=(128, 384, 768), default=768)
    parser.add_argument("--pixels", type=int, choices=(512, 2048, 4096), default=4096)
    args = parser.parse_args()
    surface = make_surface(args.cells, args.pixels)
    blob = surface.export(file_type="glb")
    replay = trimesh.load_mesh(io.BytesIO(blob), file_type="glb", process=False)
    assert len(replay.faces) == 2 * args.cells ** 2
    assert np.allclose(replay.bounds, surface.bounds)
    assert np.array_equal(np.asarray(replay.visual.material.baseColorTexture),
                          np.asarray(surface.visual.material.image))
    args.output.write_bytes(blob)
    print(json.dumps(dict(cells=args.cells, pixels=args.pixels, triangles=len(replay.faces),
                          bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest()), indent=2))
