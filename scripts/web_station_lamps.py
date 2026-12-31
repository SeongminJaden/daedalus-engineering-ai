"""Paired status lamps with equivalent emission selected by different UV sets."""
import hashlib
import io
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    atlas = Image.new("RGB", (256, 128), (0, 0, 0))
    draw = ImageDraw.Draw(atlas)
    for x, rgb in [(64, (255, 154, 0)), (192, (0, 255, 0))]:
        draw.ellipse((x-50, 14, x+49, 113), fill=rgb)
    scene = trimesh.Scene()
    for name, x, u in [("station", -.03, 0.), ("reference", .03, .5)]:
        mesh = trimesh.Trimesh(np.array([[-1,-1,0], [1,-1,0], [1,1,0], [-1,1,0]])*.02 + [x,0,0],
                               [[0,1,2], [0,2,3]], process=False)
        material = trimesh.visual.material.PBRMaterial(
            name=name, baseColorFactor=[0, 0, 0, 255], metallicFactor=0., roughnessFactor=1.,
            emissiveTexture=atlas, emissiveFactor=[1., 1., 1.])
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=[[u,0], [u+.5,0], [u+.5,1], [u,1]], material=material)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    parts = {m["name"]: m["primitives"][0] for m in doc["meshes"]}
    station = parts["station"]
    station["attributes"]["TEXCOORD_1"] = parts["reference"]["attributes"]["TEXCOORD_0"]
    doc["materials"][station["material"]]["emissiveTexture"]["texCoord"] = 1
    return encode(doc, data)


def samples(raw, force_zero=False):
    """Decode the center texel of each affine quad directly from GLB accessors."""
    doc, data = parse(raw)

    def payload(item):
        view = doc["bufferViews"][item["bufferView"]]
        start = view.get("byteOffset", 0) + item.get("byteOffset", 0)
        return data[start:start + view["byteLength"]]

    result = {}
    for mesh in doc["meshes"]:
        prim, = mesh["primitives"]
        material = doc["materials"][prim["material"]]
        binding = material.get("emissiveTexture") or material["pbrMetallicRoughness"]["baseColorTexture"]
        channel = 0 if force_zero else binding.get("texCoord", 0)
        uv = doc["accessors"][prim["attributes"][f"TEXCOORD_{channel}"]]
        coords = np.frombuffer(payload(uv), "<f4").reshape(4, 2)
        u, v = coords.mean(axis=0)
        texture = doc["textures"][binding["index"]]
        image = Image.open(io.BytesIO(payload(doc["images"][texture["source"]])))
        result[mesh["name"]] = image.getpixel((int(u*image.width), int(v*image.height)))
    return result


if __name__ == "__main__":
    path = Path("artifacts/beta/station-lamps-001/station-lamps-001.glb")
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit("Existing source differs")
    print(len(raw), hashlib.sha256(raw).hexdigest(), samples(raw), samples(raw, True))
