"""Generate a planar visibility target with constant RGB and four alpha bands."""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh


def panel(mode, texture):
    material = trimesh.visual.material.PBRMaterial(
        baseColorTexture=texture, alphaMode=mode,
        alphaCutoff=0.5 if mode == "MASK" else None, doubleSided=True)
    uv = np.array([[0., 0.], [1., 0.], [1., 1.], [0., 1.]])
    mesh = trimesh.Trimesh(vertices=np.column_stack((uv, np.zeros(4))),
                           faces=[[0, 1, 2], [0, 2, 3]], process=False,
                           visual=trimesh.visual.texture.TextureVisuals(uv=uv, material=material))
    return mesh


def build(mode):
    pixels = np.full((16, 64, 4), 255, dtype=np.uint8)
    pixels[:, :, 3] = np.repeat([0, 127, 128, 255], 16)
    texture = Image.fromarray(pixels)
    if mode != "PAIRED":
        return panel(mode, texture).export(file_type="glb")

    scene = trimesh.Scene()
    for row, alpha_mode in enumerate(("MASK", "OPAQUE")):
        mesh = panel(alpha_mode, texture)
        mesh.apply_scale([1, 0.5, 1])
        mesh.apply_translation([0, row * 0.5, 0])
        scene.add_geometry(mesh, node_name=alpha_mode, geom_name=alpha_mode)
    return scene.export(file_type="glb")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mode", choices=("MASK", "OPAQUE", "PAIRED"), default="MASK")
    args = parser.parse_args()
    blob = build(args.mode)
    args.output.write_bytes(blob)
    print(hashlib.sha256(blob).hexdigest())
