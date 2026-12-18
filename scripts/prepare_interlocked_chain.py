"""Build a static, alternating ring assembly and check individual shell topology."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def build(count=12):
    scene = trimesh.Scene()
    for i in range(count):
        ring = trimesh.creation.torus(.015, .002, major_sections=128, minor_sections=24)
        if i%2:
            ring.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
        ring.apply_translation([.0256*i,0,0])
        name = f"ring-{i:02}"
        scene.add_geometry(ring, node_name=name, geom_name=name)
    return scene.export(file_type="glb")


def shells(path):
    # Weld exact coordinate duplicates only, including splits at attribute seams.
    scene = trimesh.load_scene(path,process=False)
    mesh = scene.to_mesh()
    vertices, inverse = np.unique(mesh.vertices,axis=0,return_inverse=True)
    welded = trimesh.Trimesh(vertices,inverse.ravel()[mesh.faces],process=False)
    return sorted(welded.split(only_watertight=False,repair=False),key=lambda m:m.bounds[0,0])


def inspect(path):
    parts = shells(path)
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),faces=sum(len(m.faces) for m in parts),
                shells=[dict(faces=len(m.faces),closed=bool(m.is_watertight),
                             oriented=bool(m.is_winding_consistent),euler=int(m.euler_number),
                             center_mm=(m.bounds.mean(axis=0)*1000).round(5).tolist()) for m in parts])


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--create",action="store_true")
    args = parser.parse_args()
    if args.create:
        with args.path.open("xb") as stream:
            stream.write(build())
    print(json.dumps(inspect(args.path),indent=2,allow_nan=False))
