"""Test full square visibility through the cable harness at seven rig translations."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_stereo import PLANE, ROOT, X, Z, scene


def clip(tri):
    """Clip triangles crossing the target plane before perspective projection."""
    parts = [tri[(tri[:,:,1]>PLANE).all(axis=1)]]
    for face in tri[(tri[:,:,1].max(axis=1)>PLANE)&(tri[:,:,1].min(axis=1)<=PLANE)]:
        poly = []
        for a,b in zip(face,np.roll(face,-1,axis=0)):
            if a[1]>PLANE:
                poly.append(a)
            if (a[1]>PLANE)!=(b[1]>PLANE):
                poly.append(a+(b-a)*((PLANE-a[1])/(b[1]-a[1])))
        parts.append([[poly[0],poly[k],poly[k+1]] for k in range(1,len(poly)-1)])
    return np.concatenate(parts)


def clear(tri,camera,half=.00025,x=X,z=Z):
    """Closed projected triangle vs square using box axes and triangle edge normals."""
    result = np.ones((len(x),len(z)),bool)
    if not len(tri):
        return result
    if not PLANE<camera[1] or tri[:,:,1].max()>=camera[1] or half<0:
        raise ValueError("Invalid projection geometry")
    uv = (tri-camera)[:,:,[0,2]]*((camera[1]-PLANE)/(camera[1]-tri[:,:,1]))[:,:,None]
    uv += np.asarray(camera)[[0,2]]
    low,high = uv.min(axis=1)-half,uv.max(axis=1)+half
    i,j = np.searchsorted(x,low[:,0]),np.searchsorted(z,low[:,1])
    nx = np.searchsorted(x,high[:,0],side="right")-i
    nz = np.searchsorted(z,high[:,1],side="right")-j
    count = nx*nz
    f = np.repeat(np.arange(len(tri)),count)
    offset = np.arange(len(f))-np.repeat(count.cumsum()-count,count)
    u,v = i[f]+offset//nz[f],j[f]+offset%nz[f]
    delta = np.roll(uv,-1,axis=1)-uv
    normal = np.stack((-delta[:,:,1],delta[:,:,0]),axis=2)
    edge = (normal*uv).sum(axis=2)
    opposite = (normal*np.roll(uv,1,axis=1)).sum(axis=2)
    reach = half*np.abs(normal).sum(axis=2)
    center = normal[f,:,0]*x[u,None]+normal[f,:,1]*z[v,None]
    hit = ((center >= (np.minimum(edge,opposite)-reach)[f]-1e-16) &
           (center <= (np.maximum(edge,opposite)+reach)[f]+1e-16)).all(axis=1)
    result[u[hit],v[hit]]=False
    return result


def study(export):
    inventory=json.loads((ROOT/"workcell-web-400-cable-distance.json").read_text())
    hashes={key:inventory[key]["sha256"] for key in ("source","export")}
    models=[clip(scene(p,hashes[k])) for k,p in
            (("source",ROOT/"complex-workcell-001.glb"),("export",export))]
    rows=[]
    lost,gained=[],[]
    for shift in np.vstack((np.zeros(3),np.eye(3),-np.eye(3))):
        cams=[np.array([.575,1.240,z])+shift/1000 for z in (.0515,.0915)]
        a,b=[clear(tri,cams[0]) & clear(tri,cams[1]) for tri in models]
        lost.append(a & ~b)
        gained.append(~a & b)
        rows.append(dict(shift_mm=shift.tolist(),source=int(a.sum()),export=int(b.sum()),
                         lost=int(lost[-1].sum()),gained=int(gained[-1].sum())))
    def persistent(masks):
        u,v=np.where(np.logical_and.reduce(masks))
        return dict(count=len(u),first_xz_mm=[round(X[u[0]]*1000,3),round(Z[v[0]]*1000,3)] if len(u) else None)
    return dict(sha256=hashes,baseline_mm=40,side_mm=.5,targets=len(X)*len(Z),
                rows=rows,persistent_loss=persistent(lost),persistent_gain=persistent(gained))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2))
