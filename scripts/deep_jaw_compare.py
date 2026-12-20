"""Compare registered jaw surfaces without assuming matching indices."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.deep_jaw_bundle import ROOT, bundle, model

PARENT = "c8da4cd1785babf43394a9471b237b182e53f626e69a1f27648fd10f59fc8f32"
STATIONS = (-.003, 0., .003)


def decode(blob):
    return trimesh.load_scene(BytesIO(blob),file_type="glb",process=False).to_geometry()


def surface_key(mesh):
    # Cyclic rotations preserve winding. Keep repeated triangles and ignore indices.
    keys = []
    for tri in mesh.triangles:
        points = tuple(map(tuple,tri))
        keys.append(min(points[i:]+points[:i] for i in range(3)))
    values = np.asarray(sorted(keys),dtype="<f8")
    values[values == 0] = 0.
    return sha256(values.tobytes()).hexdigest()


def gap(front, z):
    spans = []
    for tri in front:
        xs = []
        for a,b in zip(tri,np.roll(tri,-1,axis=0)):
            if a[2] == z:
                xs.append(a[0])
            if min(a[2],b[2]) < z < max(a[2],b[2]):
                xs.append(a[0]+(b[0]-a[0])*((z-a[2])/(b[2]-a[2])))
        if xs:
            spans.append((min(xs),max(xs)))
    merged = []
    for lo,hi in sorted(spans):
        if merged and lo <= merged[-1][1]+1e-12:
            merged[-1][1] = max(hi,merged[-1][1])
        else:
            merged.append([lo,hi])
    if len(merged) not in (1,2) or abs(merged[0][0]+.008)>1e-9 or abs(merged[-1][1]-.008)>1e-9:
        raise ValueError("Missing or ambiguous front section")
    if len(merged) == 1:
        return 0.
    if abs(merged[0][1]) > 1e-9:
        raise ValueError("Fixed edge moved")
    return float((merged[1][0]-merged[0][1])*1e6)


def measure(blob):
    mesh = decode(blob)
    front = mesh.triangles[np.all(abs(mesh.triangles[:,:,1])<=1e-10,axis=1)]
    return dict(sha256=sha256(blob).hexdigest(),surface_sha256=surface_key(mesh),
                indexed_components=mesh.body_count,triangles=len(mesh.faces),
                gap_um=[gap(front,z) for z in STATIONS])


def variant(blob, scale):
    mesh = decode(blob)
    vertices = mesh.vertices.copy()
    inner = (vertices[:,0]>0) & (vertices[:,0]<3e-6)
    vertices[inner,0] *= scale
    order = np.arange(len(vertices))[::-1]
    faces = np.roll(np.argsort(order)[mesh.faces[::-1]],1,axis=1)
    return trimesh.Trimesh(vertices[order],faces,process=False).export(file_type="glb",include_normals=False)


def study(directory):
    frozen = json.loads(model.checked(ROOT/"workcell-deep-jaw-bundle-v1.json",PARENT))
    if bundle(directory,verify=True) != frozen:
        raise ValueError("Source manifest differs from registered controls")
    sources = [(directory/f"jaw-{w}um.glb").read_bytes() for w in range(3)]
    rows = []
    for w,blob in enumerate(sources):
        baseline = measure(blob)
        for label,scale in [("reordered",1.)]+([("closed",0.)] if w else []):
            candidate = measure(variant(blob,scale))
            rows.append(dict(source_um=w,operation=label,source=baseline,candidate=candidate,
                             change_um=[b-a for a,b in zip(baseline["gap_um"],candidate["gap_um"],strict=True)]))
    return dict(schema="daedalus.deep_jaw_compare.v1",parent_sha256=PARENT,
                stations_z_m=list(STATIONS),results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.directory),indent=2,sort_keys=True,allow_nan=False))
