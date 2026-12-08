"""Generate the 64 mm synthetic texture card from its analytic pixel pattern."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image


def generate(output):
    y, x = np.indices((64, 64))
    pixels = np.stack([4 * x, 4 * y, ((x // 4 + y // 8) % 2) * 255], axis=-1)
    image = Image.fromarray(pixels.astype(np.uint8))
    mesh = trimesh.Trimesh(
        vertices=[[0, 0, 0], [.064, 0, 0], [.064, .064, 0], [0, .064, 0]],
        faces=[[0, 1, 2], [0, 2, 3]], process=False,
    )
    mesh.visual = trimesh.visual.texture.TextureVisuals(
        uv=[[0, 0], [1, 0], [1, 1], [0, 1]], image=image,
    )
    glb = trimesh.exchange.gltf.export_glb(trimesh.Scene(mesh))
    output.mkdir(parents=True, exist_ok=False)
    image.save(output / "source.png")
    (output / "visual.glb").write_bytes(glb)
    manifest = {
        "schema_version": 1, "source_id": "texture_card_001",
        "output_unit": "m", "output_up_axis": "y",
        "glb_sha256": hashlib.sha256(glb).hexdigest(),
        "source_png_sha256": hashlib.sha256((output / "source.png").read_bytes()).hexdigest(),
        "source_rgb8_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
        "pixel_dimensions": list(image.size),
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    generate(parser.parse_args().output)
