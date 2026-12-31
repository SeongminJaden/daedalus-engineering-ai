"""Verify three dielectric standards on a synthetic gloss inspection carousel."""
from pathlib import Path
import re
import subprocess
import sys

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse

IOR = "KHR_materials_ior"
STANDARDS = {"low": 1.33, "reference": 1.5, "high": 2.0}


def build():
    scene = trimesh.Scene()
    for i, name in enumerate(STANDARDS):
        part = trimesh.creation.cylinder(radius=.025, height=.005, sections=256)
        angle = i * 2*np.pi/3
        part.apply_translation([.05*np.cos(angle), .05*np.sin(angle), 0.])
        part.visual = trimesh.visual.TextureVisuals(
            material=trimesh.visual.material.PBRMaterial(
                name=name, baseColorFactor=[20, 20, 20, 255],
                metallicFactor=0., roughnessFactor=.12))
        scene.add_geometry(part, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    doc["extensionsUsed"] = [IOR]
    for mat in doc["materials"]:
        if mat["name"] != "reference":
            mat["extensions"] = {IOR: {"ior": STANDARDS[mat["name"]]}}
    return encode(doc, data)


def inspect_stage(path):
    stage = subprocess.check_output(["usdcat", "--flatten", path], text=True, timeout=15)
    for name in STANDARDS:
        node = stage.split(f'def Xform "{name}"', 1)[1].split("def Xform", 1)[0]
        binding = re.search(r'material:binding = </Materials/(\w+)>', node)[1]
        material = stage.split(f'def Material "{binding}"', 1)[1].split('def Material')[0]
        print(name, binding, [s.strip() for s in material.splitlines()
                              if "inputs:ior" in s or "inputs:specular" in s or
                              "inputs:useSpecularWorkflow" in s])


if __name__ == "__main__":
    raw = build()
    doc, _ = parse(raw)
    for mesh in doc["meshes"]:
        mat = doc["materials"][mesh["primitives"][0]["material"]]
        n = mat.get("extensions", {}).get(IOR, {}).get("ior", 1.5)
        assert n == STANDARDS[mesh["name"]]
        print(mesh["name"], n, ((n-1)/(n+1))**2)
    path = Path("artifacts/beta/gloss-carousel-001/gloss-carousel-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    assert raw == path.read_bytes()
    if len(sys.argv) == 2:
        inspect_stage(sys.argv[1])
