"""Vary marker resolution or horizontal sampling phase on the decoded WEB 402 pair."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops
import trimesh


def variants(restored, *, nearest=False, phase=False):
    scene = trimesh.load_scene(restored, process=False)
    # Force lossless PNG encoding to avoid another JPEG pass on the support.
    support = scene.geometry["plate"].visual.material
    support.baseColorTexture = support.baseColorTexture.copy()
    tag = scene.geometry["tag17"]
    original = tag.visual.material.baseColorTexture
    if original.size != (160, 160):
        raise ValueError("Expected the restored 160 px marker")
    method = Image.Resampling.NEAREST if nearest else Image.Resampling.BOX
    cases = (12,) if nearest else (10, 12, 16, 20, 24, 32, 40, 160)
    uv = tag.visual.uv.copy()
    for case in (range(-8, 9, 2) if phase else cases):
        size = 10 if phase else case
        shift = case if phase else 0
        # Shift the image and its UV lookup together. The white border wraps.
        image = ImageChops.offset(original, shift, 0) if shift else original
        tag.visual.uv = uv + [shift / original.width, 0]
        raster = image.resize((size, size), method)
        tag.visual.material.baseColorTexture = raster
        blob = scene.export(file_type="glb", include_normals=True)
        saved = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        for name in ("tag17", "plate"):
            a, b = scene.geometry[name], saved.geometry[name]
            np.testing.assert_array_equal(a.vertices, b.vertices)
            np.testing.assert_array_equal(a.faces, b.faces)
            np.testing.assert_allclose(a.visual.uv, b.visual.uv, rtol=0, atol=6e-8)
            np.testing.assert_array_equal(a.visual.material.baseColorTexture,
                                          b.visual.material.baseColorTexture)
        yield case, blob


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("restored", type=Path)
    parser.add_argument("output", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--phase", action="store_true",
                       help="Shift a 10 px texture by −8 to +8 original pixels in steps of two")
    group.add_argument("--nearest", action="store_true", help="Run only the matched 12 px nearest-neighbour control")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    digests = {}
    for case, blob in variants(args.restored, nearest=args.nearest, phase=args.phase):
        suffix = "-nearest" if args.nearest else ""
        prefix = "phase" if args.phase else "tag"
        (args.output / f"{prefix}-{case}{suffix}.glb").write_bytes(blob)
        digests[case] = hashlib.sha256(blob).hexdigest()
    print(json.dumps(digests, indent=2))
