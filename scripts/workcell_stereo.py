"""Common visibility of bench inspection points through the job 400 cable harness."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]/"docs/physical_ai"
X = np.arange(25,1126,5)/1000
Z = (44.5+9*np.arange(7)[:,None]+np.arange(-6,7)*.25).ravel()/1000
PLANE = .7401


def visible(triangles,camera,x=X,z=Z):
    """Project intervening triangles onto a sorted rectangular target grid."""
    mask = np.ones((len(x),len(z)),dtype=bool)
    tri = triangles[triangles[:,:,1].max(axis=1)>PLANE]
    tri = tri[(tri[:,:,2].max(axis=1)>=min(z[0],camera[2])) &
              (tri[:,:,2].min(axis=1)<=max(z[-1],camera[2]))]
    if not len(tri):
        return mask
    if tri[:,:,1].max()>=camera[1]:
        raise ValueError("Camera must be above all blockers")
    uv = (tri-camera)[:,:,[0,2]]*((camera[1]-PLANE)/(camera[1]-tri[:,:,1]))[:,:,None]
    uv += np.asarray(camera)[[0,2]]
    a,b = uv.min(axis=1),uv.max(axis=1)
    i,j = np.searchsorted(x,a[:,0]),np.searchsorted(z,a[:,1])
    nx = np.searchsorted(x,b[:,0],side="right")-i
    nz = np.searchsorted(z,b[:,1],side="right")-j
    count = nx*nz
    f = np.repeat(np.arange(len(tri)),count)
    offset = np.arange(len(f))-np.repeat(count.cumsum()-count,count)
    u,v = i[f]+offset//nz[f],j[f]+offset%nz[f]
    p = uv[f]-np.column_stack((x[u],z[v]))[:,None,:]
    cross = p[:,:,0]*np.roll(p[:,:,1],-1,axis=1)-p[:,:,1]*np.roll(p[:,:,0],-1,axis=1)
    inside = (cross>=-1e-16).all(axis=1)|(cross<=1e-16).all(axis=1)
    weights = np.roll(cross[inside],-1,axis=1)
    # Perspective-correct depth also handles faces that cross the target plane.
    depth = camera[1]-tri[f[inside],:,1]
    before = abs((weights/depth).sum(axis=1))*(camera[1]-PLANE)>abs(weights.sum(axis=1))
    mask[u[inside][before],v[inside][before]]=False
    return mask


def scene(path,digest,shift=False):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Unexpected workcell digest")
    model=trimesh.load_scene(path,process=False)
    parts=[]
    for node in model.graph.nodes_geometry:
        pose,key=model.graph[node]
        tri=model.geometry[key].copy().apply_transform(pose).triangles
        if shift and node=="cable-3":
            tri=tri+[0,0,.001]
        parts.append(tri)
    return np.concatenate(parts)


def study(export):
    inventory=json.loads((ROOT/"workcell-web-400-cable-distance.json").read_text())
    hashes={key:inventory[key]["sha256"] for key in ("source","export")}
    source=ROOT/"complex-workcell-001.glb"
    models=dict(source=scene(source,hashes["source"]),shift=scene(source,hashes["source"],True),
                export=scene(export,hashes["export"]))
    rows=[]
    for baseline in (0,40,80):
        reference=None
        for key,tri in models.items():
            left,right=[visible(tri,[.575,1.240,.0715+s*baseline/2000]) for s in (-1,1)]
            both=left & right
            if reference is None:
                reference=both
            rows.append(dict(model=key,baseline_mm=baseline,both=int(both.sum()),
                             one=int((left^right).sum()),neither=int((~(left|right)).sum()),
                             lost=int((reference & ~both).sum()),gained=int((~reference & both).sum()),
                             shared_per_gap=both.reshape(len(X),7,-1).sum(axis=(0,2)).tolist(),
                             mask_sha256=hashlib.sha256(both.tobytes()).hexdigest()))
    return dict(sha256=hashes,points=len(X)*len(Z),rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2))
