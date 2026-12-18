"""Isolate stereo blockers and integrate a synthetic bright square over pixel footprints."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.workcell_stereo import PLANE, ROOT, visible


def pixel_counts(mask, n):
    """Box-integrate a five-pixel square with a dark surround at 16 grid phases."""
    if n<=0 or n%4 or mask.shape!=(5*n,5*n):
        raise ValueError("Expected five pixels per axis and a multiple of four subsamples")
    counts=[]
    for i in range(0,n,n//4):
        for j in range(0,n,n//4):
            field=np.pad(mask,((i,n-i),(j,n-j)))
            energy=field.reshape(6,n,6,n).sum(axis=(1,3))
            counts.append(int((energy*2>=n*n).sum()))
    return counts


def isolate(parts, camera, x, z):
    """Culling by the segment bundle's enclosing box is independent of node names."""
    low=np.minimum(camera,[x[0],PLANE,z[0]])
    high=np.maximum(camera,[x[-1],PLANE,z[-1]])
    blockers={}
    for name,tri in parts.items():
        keep=(tri.max(axis=1)>=low).all(axis=1)&(tri.min(axis=1)<=high).all(axis=1)
        if keep.any():
            mask=visible(tri[keep],camera,x,z)
            if not mask.all():
                blockers[name]=mask
    full=np.ones((len(x),len(z)),bool)
    for mask in blockers.values():
        full &= mask
    return full,blockers


def study(export,n=16):
    plan=json.loads((ROOT/"workcell-web-400-stereo-patch.json").read_bytes())
    rows=[]
    offset=((np.arange(5*n)+.5)/(5*n)-.5)*.0005
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=plan["sha256"][key]:
            raise ValueError("Wrong workcell model")
        model=trimesh.load_scene(path,process=False)
        parts={}
        for node in model.graph.nodes_geometry:
            transform,geometry=model.graph[node]
            parts[node]=model.geometry[geometry].copy().apply_transform(transform).triangles
        for witness in ("persistent_loss","persistent_gain"):
            center=plan[witness]["first_xz_mm"]
            x,z=[v*.001+offset for v in center]
            views=[]
            for cz in (.0515,.0915):
                camera=np.array([.575,1.240,cz])
                full,blockers=isolate(parts,camera,x,z)
                if not np.array_equal(full,visible(np.concatenate(list(parts.values())),camera,x,z)):
                    raise ValueError("Per-node and assembled masks disagree")
                views.append(dict(camera_z_m=cz,blockers=sorted(blockers),visible_fraction=float(full.mean()),
                                  bright_pixels=pixel_counts(full,n)))
            common=np.minimum(*[v["bright_pixels"] for v in views])
            rows.append(dict(model=key,witness=witness,xz_mm=center,views=views,
                             phases_passing={str(k):int((common>=k).sum()) for k in (16,20,24)}))
    return dict(sha256=plan["sha256"],pixel_pitch_mm=.1,subsamples_per_axis=n,
                phase_fractions=[0,.25,.5,.75],rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    parser.add_argument("--samples",type=int,choices=(8,16,32),default=16)
    args=parser.parse_args()
    print(json.dumps(study(args.export,args.samples),indent=2))
