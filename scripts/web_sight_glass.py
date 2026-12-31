"""Three front views of a level indicator. Inspect material transfer, not radiance."""
from pathlib import Path

import trimesh

from scripts.prepare_animated_slide import encode, parse

EXT = "KHR_materials_transmission"
PANES = {"window": 1., "blank": 0.}


def build():
    scene = trimesh.Scene()
    for name, x, z, size, value in [
        ("back", 0, -20, [180, 60, 2], 8),
        ("level", 0, -18, [180, 8, 1], 240),
        ("window", -60, 0, [50, 50, 2], 255),
        ("blank", 0, 0, [50, 50, 2], 255),
    ]:
        part = trimesh.creation.box(size)
        part.apply_translation([x, 0, z])
        part.apply_scale(.001)
        part.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(
                name=name, baseColorFactor=[value]*3 + [255],
                metallicFactor=0., roughnessFactor=.05, alphaMode="OPAQUE"))
        scene.add_geometry(part, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    doc["extensionsUsed"] = [EXT]
    for mat in doc["materials"]:
        if mat["name"] in PANES:
            mat["extensions"] = {EXT: {"transmissionFactor": PANES[mat["name"]]}}
    return encode(doc, data)


if __name__ == "__main__":
    raw = build()
    doc, _ = parse(raw)
    for mesh in doc["meshes"]:
        prim, = mesh["primitives"]
        mat = doc["materials"][prim["material"]]
        bounds = doc["accessors"][prim["attributes"]["POSITION"]]
        print(mesh["name"], bounds["min"], bounds["max"], mat.get("extensions"))
    path = Path("artifacts/beta/sight-glass-001/sight-glass-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
