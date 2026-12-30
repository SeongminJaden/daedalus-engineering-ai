"""Synthetic AGV docking target with inward arrows and a baked reference."""
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    tile = Image.new("RGB", (256, 128), (25, 31, 38))
    ImageDraw.Draw(tile).polygon([(24, 50), (140, 50), (140, 16), (232, 64),
                                  (140, 112), (140, 78), (24, 78)], fill=(245, 193, 34))
    baked = Image.new("RGB", (512, 128))
    baked.paste(tile)
    baked.paste(ImageOps.mirror(tile), (256, 0))
    scene = trimesh.Scene()
    for name, y, image, span in [("mirror", .45, tile, 2), ("reference", .25, baked, 1)]:
        mesh = trimesh.Trimesh([[-.32, y-.08, 0], [.32, y-.08, 0],
                                [.32, y+.08, 0], [-.32, y+.08, 0]],
                               [[0, 1, 2], [0, 2, 3]], process=False)
        mat = trimesh.visual.material.PBRMaterial(name=name, baseColorTexture=image,
                                                   metallicFactor=0, roughnessFactor=.8)
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=[[0, 0], [span, 0], [span, 1], [0, 1]], material=mat)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    doc["samplers"] = [dict(wrapS=33648, wrapT=33071), dict(wrapS=33071, wrapT=33071)]
    for mat in doc["materials"]:
        index = mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]
        doc["textures"][index]["sampler"] = 0 if mat["name"] == "mirror" else 1
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/dock-marker-001/dock-marker-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    if raw != path.read_bytes():
        raise SystemExit("Existing marker differs")
    print(len(raw), hashlib.sha256(raw).hexdigest())
