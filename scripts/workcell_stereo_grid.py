"""Apply the two-witness stereo detector to every workcell inspection site."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.workcell_stereo import PLANE, ROOT, X, Z, scene
from scripts.workcell_stereo_patch import clip


def scan(uv,x,z):
    """Union the projected triangle intervals on each constant-X scanline."""
    lo=np.searchsorted(x,uv[:,:,0].min(axis=1))
    hi=np.searchsorted(x,uv[:,:,0].max(axis=1),side="right")
    face=np.repeat(np.arange(len(uv)),hi-lo)
    col=lo[face]+np.arange(len(face))-np.repeat(np.cumsum(hi-lo)-(hi-lo),hi-lo)
    a=uv[face]
    b=np.roll(a,1,axis=1)
    dx=b[:,:,0]-a[:,:,0]
    t=np.divide(x[col,None]-a[:,:,0],dx,out=np.full_like(dx,np.nan),where=dx!=0)
    edge=np.where((t>=0)&(t<=1),a[:,:,1]+(b[:,:,1]-a[:,:,1])*t,np.nan)
    valid=np.isfinite(edge).any(axis=1)
    begin=np.searchsorted(z,np.nanmin(edge[valid],axis=1))
    end=np.searchsorted(z,np.nanmax(edge[valid],axis=1),side="right")
    diff=np.zeros((len(x),len(z)+1),np.int32)
    np.add.at(diff,(col[valid],begin),1)
    np.add.at(diff,(col[valid],end),-1)
    return diff[:,:-1].cumsum(axis=1,dtype=np.int32)==0


def integrate(masks,n):
    """Sum quarter-pixel tiles, preserving ties and the original phase order."""
    q=n//4
    tiles=masks.reshape(-1,20,q,20,q).sum(axis=(2,4),dtype=np.int32)
    counts=[]
    for i in range(4):
        for j in range(4):
            padded=np.pad(tiles,((0,0),(i,4-i),(j,4-j)))
            energy=padded.reshape(-1,6,4,6,4).sum(axis=(2,4))
            counts.append((energy*2>=n*n).sum(axis=(1,2)))
    return np.stack(counts,axis=1)


def camera_counts(tri,cz,n):
    cam=np.array([.575,1.240,cz])
    uv=(tri-cam)[:,:,[0,2]]*((cam[1]-PLANE)/(cam[1]-tri[:,:,1]))[:,:,None]+cam[[0,2]]
    offset=((np.arange(5*n)+.5)/(5*n)-.5)*.0005
    z=(Z[:,None]+offset).ravel()
    order=np.argsort(z)
    undo=np.argsort(order)
    low,high=uv[:,:,0].min(axis=1),uv[:,:,0].max(axis=1)
    rows=[]
    for center in X:
        x=center+offset
        subset=uv[(high>=x[0])&(low<=x[-1])]
        mask=scan(subset,x,z[order])[:,undo]
        rows.append(integrate(mask.reshape(len(x),len(Z),-1).transpose(1,0,2),n))
    return np.array(rows,dtype=np.uint8)


def study(export,n):
    plan=json.loads((ROOT/"workcell-web-400-stereo-pixels.json").read_text())
    common=[]
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        tri=clip(scene(path,plan["sha256"][key]))
        views=[camera_counts(tri,z,n) for z in (.0515,.0915)]
        if n==plan["subsamples_per_axis"]:
            for row in plan["rows"]:
                if row["model"]!=key:
                    continue
                x,z=row["xz_mm"]
                for data,saved in zip(views,row["views"],strict=True):
                    if data[np.argmin(abs(X*1000-x)),np.argmin(abs(Z*1000-z))].tolist()!=saved["bright_pixels"]:
                        raise ValueError("Witness differs from independent projection")
        common.append(np.minimum(*views))
    rows=[]
    for threshold in (16,20,24):
        a,b=[v>=threshold for v in common]
        lost,gained=a&~b,b&~a
        rows.append(dict(min_pixels=threshold,source=int(a.sum()),export=int(b.sum()),
                         lost=int(lost.sum()),gained=int(gained.sum()),
                         always_lost=int(lost.all(axis=2).sum()),always_gained=int(gained.all(axis=2).sum()),
                         ever_lost=int(lost.any(axis=2).sum()),ever_gained=int(gained.any(axis=2).sum()),
                         lost_per_gap=lost.reshape(len(X),7,-1).sum(axis=(0,2)).tolist(),
                         gained_per_gap=gained.reshape(len(X),7,-1).sum(axis=(0,2)).tolist()))
    return dict(sha256=plan["sha256"],sites=len(X)*len(Z),phases=16,subsamples=n,
                count_digests=[hashlib.sha256(v.tobytes()).hexdigest() for v in common],rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    parser.add_argument("--samples",type=int,choices=(8,16),default=16)
    args=parser.parse_args()
    print(json.dumps(study(args.export,args.samples),indent=2))
