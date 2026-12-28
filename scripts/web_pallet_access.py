"""Synthetic wrapped pallet. Measure fork access before considering a WEB trial."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import trimesh

OUT = Path("artifacts/beta/pallet-access-001")


def build():
    scene = trimesh.Scene()
    label = Image.new("RGB", (512, 192), "ivory")
    draw = ImageDraw.Draw(label)
    for j, bit in enumerate("10110010111000101011010011100110100110110"):
        if bit == "1":
            draw.rectangle((51+10*j, 26, 60+10*j, 130), fill="black")
    draw.text((51, 146), "SYNTHETIC   /   LOT 07    /    UP", fill="black")
    for name, size, rgba, roughness in [
        ("deck", [1200, 22, 800], [161, 120, 75, 255], .84),
        ("runner", [90, 98, 800], [139, 98, 54, 255], .90),
        ("carton", [390, 250, 390], [178, 135, 91, 255], .96),
        ("film", [1184, 748, 788], [170, 207, 240, 36], .16),
        ("label", [160, 60, .2], [255]*4, .65),
    ]:
        mesh = trimesh.creation.box(extents=np.array(size)/1000)
        material = trimesh.visual.material.PBRMaterial(
            name=name, baseColorFactor=rgba, metallicFactor=0., roughnessFactor=roughness,
            alphaMode="BLEND" if name=="film" else "OPAQUE",
            baseColorTexture=label if name=="label" else None)
        uv = mesh.vertices[:, :2]/mesh.extents[:2] + .5 if name=="label" else None
        mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=material)
        scene.geometry[name] = mesh

    def place(kind, index, xyz):
        scene.graph.update(frame_to=f"{kind}-{index}", geometry=kind,
                           matrix=trimesh.transformations.translation_matrix(np.array(xyz)/1000))

    for i, y in enumerate([11, 131]):
        place("deck", i, [0, y, 0])
    for i, x in enumerate([-555, 0, 555]):
        place("runner", i, [x, 71, 0])
    for layer in range(3):
        y = 267+250*layer
        for col, x in enumerate([-395, 0, 395]):
            index = layer*3+col
            for side, z in enumerate([-197, 197]):
                place("carton", 2*index+side, [x, y, z])
            place("label", index, [x, y, 392.2])
    place("film", 0, [0, 517, 0])
    return scene.export(file_type="glb")


def measure(blob, lift_mm=0):
    """Signed AABB separation for axis-aligned boxes over the full insertion."""
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    obstacles = [mesh.bounds*1000 for mesh in scene.dump()]
    if len(obstacles) != 33:
        raise ValueError("Unexpected source inventory")
    margins = []
    for x in [-275, 275]:
        low = np.array([x-60, 46+lift_mm, -400])
        high = np.array([x+60, 96+lift_mm, 1100])
        margins.append(float(min(np.maximum(a-high, low-b).max() for a,b in obstacles)))
    return margins


if __name__ == "__main__":
    raw = build()
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT/"pallet-access-001.glb"
    if path.exists() and path.read_bytes() != raw:
        raise ValueError("Preserve existing fixture")
    path.write_bytes(raw)
    print(json.dumps(dict(sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw),
                          nominal_mm=measure(raw), raised_25_mm=measure(raw,25)), indent=2))
