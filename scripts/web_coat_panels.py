"""Synthetic automotive paint inspection across three cylindrical panels."""

from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse

EXT = "KHR_materials_clearcoat"
COATS = {"bare": None, "polished": 0.12, "satin": 0.55}


def build():
    scene = trimesh.Scene()
    angle = np.repeat(np.linspace(-0.5, 0.5, 257), 2)
    sine, cosine = np.sin(angle), np.cos(angle)
    normals = np.column_stack([sine, np.zeros_like(angle), cosine])
    a = np.arange(0, 512, 2)
    faces = np.vstack(
        [np.column_stack([a, a + 2, a + 1]), np.column_stack([a + 1, a + 2, a + 3])]
    )
    for i, name in enumerate(COATS):
        xyz = np.column_stack(
            [
                0.08 * (i - 1) + 0.07 * sine,
                np.tile([-0.03, 0.03], 257),
                0.07 * (cosine - 1),
            ]
        )
        panel = trimesh.Trimesh(xyz, faces, vertex_normals=normals, process=False)
        panel.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(
                name=name,
                baseColorFactor=[22, 38, 72, 255],
                metallicFactor=0.0,
                roughnessFactor=0.8,
            )
        )
        scene.add_geometry(panel, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    doc["extensionsUsed"] = [EXT]
    for mat in doc["materials"]:
        value = COATS[mat["name"]]
        if value is not None:
            mat["extensions"] = {
                EXT: {"clearcoatFactor": 1.0, "clearcoatRoughnessFactor": value}
            }
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/coat-panels-001/coat-panels-001.glb")
    path.parent.mkdir(exist_ok=True, parents=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
