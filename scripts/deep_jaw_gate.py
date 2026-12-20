"""Serialize paired gate variants and recover registration limits from decoded geometry."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.deep_jaw_asymmetric import clearance, plan

compare = clearance.compare
PARENT = "205dd29cb8b373f0e3751c599ad7a36a90a2891cce7a7def1479f61462b8fd2c"


def encode(source, width, fractions):
    a,b = fractions
    pieces = [source.subdivide()]
    for lo,hi,z in ((0.,a,-.0005),(b,1.,.0005)):
        box = trimesh.creation.box(extents=[width*(hi-lo),.0001,.0004])
        box.apply_translation([width*(hi+lo)/2,.00005,z])
        pieces.append(box)
    return trimesh.util.concatenate(pieces).export(file_type="glb",include_normals=False)


def recover(blob):
    mesh = compare.decode(blob)
    parts = mesh.split(only_watertight=False,repair=False)
    if len(parts)!=5 or not all(p.is_volume for p in parts):
        raise ValueError("Expected five closed indexed components")
    front = sorted((p for p in parts if p.bounds[0,1] == 0),key=lambda p:p.extents[2])
    if len(front)!=4:
        raise ValueError("Expected two jaws and two gates on the front plane")
    left,right = sorted(front[2:],key=lambda p:p.bounds[0,0])
    if left.bounds[1,0]!=0 or right.bounds[0,0]<=0:
        raise ValueError("Unregistered jaw edges")
    width = float(right.bounds[0,0])
    boxes = []
    for p in sorted(front[:2],key=lambda p:p.bounds[0,2]):
        if set(map(tuple,p.vertices)) != set(product(*p.bounds.T)):
            raise ValueError("Expected rectangular gate corners")
        (a,_,c),(b,_,d) = p.bounds.tolist()
        boxes.append([a,b,c,d])
    if boxes[0][0]!=0 or boxes[1][1]!=width:
        raise ValueError("Detached patch")
    return width,boxes


def study(directory, export=None):
    checked = compare.model.checked
    prior = json.loads(checked(compare.ROOT/"workcell-deep-jaw-asymmetric-v1.json",PARENT))
    compare.bundle(directory,verify=True)
    rows,files = [],{}
    for ref in prior["results"]:
        w = ref["width_um"]
        source = compare.decode((directory/f"jaw-{w}um.glb").read_bytes())
        edges = ref["gate_edges_fraction"]
        blob = encode(source,float(np.float32(w*1e-6)),edges)
        digest = sha256(blob).hexdigest()
        if edges == [.5,.5] and digest != ref["source_sha256"]:
            raise ValueError("Changed symmetric source")
        name = f"jaw-{w}um-{round(edges[0]*100)}-{round(edges[1]*100)}.glb"
        files[name] = blob
        width,boxes = recover(blob)
        if width != np.float32(w*1e-6):
            raise ValueError("Decoded jaw width changed")
        probe = float(np.float32(w*1e-6))*.3
        slope = ref["slope_um_per_mm"]*.001
        actual = plan(boxes,probe,.0004,slope)
        old = ref["replanned"]
        if (old is None) != (actual is None):
            raise ValueError("Route feasibility changed on serialization")
        delta = None
        if old:
            delta = actual["square_supremum_nm"]-old["square_supremum_nm"]
            r = old["verified_half_width_nm"]*1e-9
            path = [[z,x-r] for z,x in old["path_zx_m"]]
            if not clearance.verify(path,boxes,width,probe+2*r,.0004+2*r,slope):
                raise ValueError("Prior expanded witness lost clearance")
        rows.append(dict(file=name,sha256=digest,bytes=len(blob),bounds_xmin_xmax_zmin_zmax_m=boxes,
                         analytic_nm=old and old["square_supremum_nm"],decoded_nm=actual and actual["square_supremum_nm"],
                         difference_nm=delta,prior_path_verified=True if old else None))
    report = dict(schema="daedalus.deep_jaw_gate.v1",parent_sha256=PARENT,results=rows)
    if export is not None:
        export.mkdir(parents=True,exist_ok=False)
        for name,data in files.items():
            (export/name).write_bytes(data)
        (export/"manifest.json").write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.directory,args.export),indent=2,sort_keys=True,allow_nan=False))
