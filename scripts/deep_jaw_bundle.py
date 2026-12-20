"""Export or audit the three registered synthetic inspection jaw controls."""
import argparse
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.seam_jaw_validation import ROOT, fixture_blob, model

PARENT = "a1bf0c0bf06d1f11b981e6972fc76a50026935b22c6102f41a070fa4e36f8691"


def inspect(blob, width):
    scene = trimesh.load_scene(BytesIO(blob),file_type="glb",process=False)
    mesh = scene.to_geometry()
    parts = sorted(mesh.split(only_watertight=False,repair=False), key=lambda p:p.bounds[0,0])
    if len(parts) != 3 or mesh.body_count != 3 or len(mesh.vertices) != 24:
        raise ValueError("Expected three independent indexed solids")
    # Check all world corners in micrometres, independent of face and vertex ordering.
    corners = [list(product((-8000,0),(0,4000),(-6000,6000))),
               [(x,y-.12*x,z) for x,y,z in product((-5,5),(2,1002),(-5500,5500))],
               list(product((width,8000),(0,4000),(-6000,6000)))]
    for part,expected in zip(parts,corners,strict=True):
        if not part.is_volume or len(part.faces) != 12 or len(part.vertices) != 8:
            raise ValueError("Expected closed oriented boxes")
        target = (np.array(expected)*1e-6).astype(np.float32)
        if set(map(tuple,part.vertices)) != set(map(tuple,target)):
            raise ValueError("World registration or dimensions changed")
    left,plate,right = parts
    return dict(bytes=len(blob),sha256=sha256(blob).hexdigest(),indexed_components=mesh.body_count,
                triangles=len(mesh.faces),gap_um=float((right.bounds[0,0]-left.bounds[1,0])*1e6),
                minimum_backing_depth_um=float(plate.bounds[0,1]*1e6))


def bundle(directory, *, verify=False):
    source = json.loads(model.checked(ROOT/"workcell-seam-deep-jaw-v1.json",PARENT))
    pins = {0:source["reference_sha256"]}
    pins.update({row["widths_um"][0]:row["mesh_sha256"] for row in source["results"]
                 if row["widths_um"][0] == row["widths_um"][1]})
    files = {}
    for width in (0,1,2):
        name = f"jaw-{width}um.glb"
        blob = ((directory/name).read_bytes() if verify else
                fixture_blob([width,width],source["depth_um"],slope=source["slope"])[2])
        if sha256(blob).hexdigest() != pins[width]:
            raise ValueError(f"Unrecognized source bytes for {name}")
        files[name] = blob
    report = dict(schema="daedalus.deep_jaw_bundle.v1",parent_sha256=PARENT,
                  frame="metres, camera along +Y, front plane Y=0",
                  files={name:inspect(blob,w) for w,(name,blob) in enumerate(files.items())})
    manifest = json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n"
    if verify:
        if (directory/"manifest.json").read_bytes() != manifest.encode():
            raise ValueError("Manifest mismatch")
    else:
        directory.mkdir(parents=True,exist_ok=False)
        for name,blob in files.items():
            (directory/name).write_bytes(blob)
        (directory/"manifest.json").write_bytes(manifest.encode())
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--verify",action="store_true")
    args = parser.parse_args()
    print(json.dumps(bundle(args.directory,verify=args.verify),indent=2,sort_keys=True,allow_nan=False))
