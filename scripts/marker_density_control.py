"""Vary only the restored marker image resolution on the decoded WEB 402 pair."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh


def variants(restored, *, nearest=False):
    scene = trimesh.load_scene(restored, process=False)
    # Force lossless PNG encoding to avoid another JPEG pass on the support.
    support = scene.geometry["plate"].visual.material
    support.baseColorTexture = support.baseColorTexture.copy()
    tag = scene.geometry["tag17"]
    original = tag.visual.material.baseColorTexture
    if original.size != (160, 160):
        raise ValueError("Expected the restored 160 px marker")
    method = Image.Resampling.NEAREST if nearest else Image.Resampling.BOX
    for size in ((12,) if nearest else (10, 12, 16, 20, 24, 32, 40, 160)):
        raster = original.resize((size, size), method)
        tag.visual.material.baseColorTexture = raster
        blob = scene.export(file_type="glb", include_normals=True)
        saved = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        for name in ("tag17", "plate"):
            a, b = scene.geometry[name], saved.geometry[name]
            np.testing.assert_array_equal(a.vertices, b.vertices)
            np.testing.assert_array_equal(a.faces, b.faces)
            np.testing.assert_array_equal(a.visual.uv, b.visual.uv)
            np.testing.assert_array_equal(a.visual.material.baseColorTexture,
                                          b.visual.material.baseColorTexture)
        yield size, blob


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--nearest", action="store_true", help="Run only the matched 12 px nearest-neighbour control")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    digests = {}
    for size, blob in variants(args.restored, nearest=args.nearest):
        suffix = "-nearest" if args.nearest else ""
        (args.output / f"tag-{size}{suffix}.glb").write_bytes(blob)
        digests[size] = hashlib.sha256(blob).hexdigest()
    print(json.dumps(digests, indent=2))
