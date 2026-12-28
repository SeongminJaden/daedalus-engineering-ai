"""Synthetic battery inspection panel. Test emissive status independently of lighting."""
import hashlib
import io
import json

import numpy as np
from PIL import Image, ImageDraw
import trimesh

from scripts.prepare_animated_slide import parse
from scripts.web_packaging_label_margin import linear


def build():
    scene = trimesh.Scene()
    for name, size, center, color, metal in [
        ("housing", [80, 32, 12], [0, 0, -6], [30, 37, 44], .1),
        ("insulator", [76, 9, 2], [0, 9, 1], [75, 85, 89], 0),
        ("busbar", [68, 5, 1], [0, 9, 2.5], [184, 111, 65], .9),
    ]:
        part = trimesh.creation.box(extents=np.array(size) / 1000)
        part.apply_translation(np.array(center) / 1000)
        part.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            baseColorFactor=color + [255], metallicFactor=metal, roughnessFactor=.45))
        scene.add_geometry(part, node_name=name, geom_name=name)
    image = Image.new("RGB", (256, 64))
    draw = ImageDraw.Draw(image)
    for x, level in zip((32, 96, 160, 224), (255, 0, 192, 255)):
        draw.ellipse((x-16, 16, x+15, 47), fill=(0, level, 0))
    panel = trimesh.Trimesh(np.array([[-32,-14,1], [32,-14,1], [32,2,1], [-32,2,1]]) / 1000,
                            [[0,1,2], [0,2,3]], process=False)
    material = trimesh.visual.material.PBRMaterial(
        baseColorFactor=[12, 12, 12, 255], metallicFactor=0., roughnessFactor=.6,
        emissiveTexture=image, emissiveFactor=[1., 1., 1.])
    panel.visual = trimesh.visual.TextureVisuals(uv=[[0,0], [1,0], [1,1], [0,1]], material=material)
    scene.add_geometry(panel, node_name="status", geom_name="status")
    return scene.export(file_type="glb")


def inspect(blob):
    doc, binary = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == "status"]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    mat = doc["materials"][prim["material"]]
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    transform, key = scene.graph["status"]
    panel = scene.geometry[key].copy().apply_transform(transform)
    if not np.allclose(panel.bounds, [[-.032,-.014,.001],[.032,.002,.001]], atol=1e-7, rtol=0):
        raise ValueError("Unregistered status panel")
    if "emissiveTexture" not in mat:
        raise ValueError("Missing emission map, check for rebaking")
    binding = mat["emissiveTexture"]
    if binding.get("texCoord", 0) or binding.get("extensions") or mat.get("extensions"):
        raise ValueError("Unsupported material or texture transform")
    image = doc["images"][doc["textures"][binding["index"]]["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view.get("byteOffset", 0)
    rgb = np.asarray(Image.open(io.BytesIO(binary[start:start+view["byteLength"]])).convert("RGB"))
    height, width = rgb.shape[:2]
    levels = []
    for x in (-24, -8, 8, 24):
        point = np.array([x, -6, 1]) / 1000
        weights = trimesh.triangles.points_to_barycentric(
            panel.triangles, np.tile(point, (len(panel.faces), 1)))
        face, = np.flatnonzero(weights.min(axis=1) >= -1e-8)
        u, v = weights[face] @ panel.visual.uv[panel.faces[face]]
        if not (0 < u < 1 and 0 < v < 1):
            raise ValueError("Sample outside panel texture")
        green = linear(rgb[int((1-v)*height), int(u*width)])[1]
        levels.append(float(green * mat.get("emissiveFactor", [0,0,0])[1]))
    return dict(linear_green=levels, bits="".join("1" if x >= .25 else "0" for x in levels))


if __name__ == "__main__":
    blob = build()
    print(json.dumps(dict(sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob),
                          scope="local synthetic panel", **inspect(blob)), indent=2))
