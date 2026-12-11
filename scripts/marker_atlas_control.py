"""Rebake the job 402 marker at its measured UV bounds on a private white atlas."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh


def weights(count, start, end, samples, method):
    """Map a unit source strip onto fractional pixel edges, padding with white."""
    edges = np.linspace(start, end, samples + 1)
    pixels = np.arange(count)[:, None]
    if method == "point":
        return ((pixels + .5 >= edges[:-1]) & (pixels + .5 < edges[1:])).astype(float)
    if method != "area":
        raise ValueError(method)
    return np.maximum(0, np.minimum(pixels + 1, edges[1:]) - np.maximum(pixels, edges[:-1]))


def variants(directory):
    scene = trimesh.load_scene(directory / "decoded.glb", process=False)
    ref = trimesh.load_scene(directory / "restored.glb", process=False).geometry["tag17"]
    tag = scene.geometry["tag17"]
    np.testing.assert_array_equal(tag.vertices, ref.vertices)
    uv = tag.visual.uv
    unit = (uv - uv.min(axis=0)) / np.ptp(uv, axis=0)
    u, v = ref.visual.uv.T
    np.testing.assert_allclose(unit, np.column_stack((v, 1 - u)), atol=1e-6)
    source = np.rot90(np.asarray(ref.visual.material.baseColorTexture.convert("L")), -1)
    width, height = tag.visual.material.baseColorTexture.size
    np.testing.assert_equal((width, height), (23, 27))
    # Isolate the tag from its original shared atlas and JPEG re-encoding.
    support = scene.geometry["plate"].visual.material
    support.baseColorTexture = support.baseColorTexture.copy()
    tag.visual.material = tag.visual.material.copy()
    for scale in (1, 2, 4):
        w, h = scale * width, scale * height
        x, y = uv[:, 0] * w, (1 - uv[:, 1]) * h
        for method in ("area", "point"):
            wx = weights(w, x.min(), x.max(), source.shape[1], method)
            wy = weights(h, y.min(), y.max(), source.shape[0], method)
            raster = 255. - wy @ (255. - source) @ wx.T
            image = Image.fromarray(np.rint(raster).clip(0, 255).astype(np.uint8)).convert("RGB")
            tag.visual.material.baseColorTexture = image
            blob = scene.export(file_type="glb", include_normals=True)
            saved = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
            for name in ("tag17", "plate"):
                a, b = scene.geometry[name], saved.geometry[name]
                np.testing.assert_array_equal(a.vertices, b.vertices)
                np.testing.assert_array_equal(a.faces, b.faces)
                np.testing.assert_array_equal(a.visual.uv, b.visual.uv)
                np.testing.assert_array_equal(a.visual.material.baseColorTexture,
                                              b.visual.material.baseColorTexture)
            yield f"{method}-{scale}", blob


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    digests = {}
    for name, blob in variants(args.directory):
        (args.output / f"{name}.glb").write_bytes(blob)
        digests[name] = hashlib.sha256(blob).hexdigest()
    print(json.dumps(digests, indent=2))
