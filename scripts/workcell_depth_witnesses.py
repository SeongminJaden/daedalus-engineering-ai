"""Recover unique world rays and local surface distances from WEB 400 depth outliers."""
from fractions import Fraction
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts.workcell_instance_transfer import pixels, EXPORT
from scripts.workcell_stereo import scene

PARENT = "3b4cca45337691877fb2ccd33c7765c502693a69955a7fd279de372861be0d15"


def rays(cases):
    coords = {n:np.array([x,z])*1000 for n,x,z in pixels.labels.sites()}
    grouped = {}
    for case in cases:
        width = case["width_px"]
        for w in case["depth_witnesses"]:
            phase = pixels.PHASES[w["phase"]]
            offset = np.array([-65,-800])
            point = coords[w["site"]]+pixels.PATCH[w["patch"]]
            pitch = 1280/width
            # Reproduce the original floating-point cell selection before deduplication.
            uv = (point-(offset+phase*pitch))/pitch
            boundary = bool(np.any(abs(uv-np.rint(uv))<1e-10))
            indices = np.floor(uv).astype(int)
            key = tuple(int(o)+Fraction(80*int(16*i+16*p+8),width)
                        for o,i,p in zip(offset,indices,phase))
            grouped.setdefault(key,[]).append(dict(width_px=width,grid_boundary=boundary,**w))
    return grouped


def hit(tri, xz):
    projected = tri[:,:,[0,2]]
    mask = ((projected.min(1)<=xz)&(projected.max(1)>=xz)).all(1)
    ids = np.flatnonzero(mask)
    best = None
    for i in ids:
        a,b,c = projected[i]
        mat = np.column_stack([b-a,c-a])
        if abs(np.linalg.det(mat)) < 1e-12:
            continue
        u,v = np.linalg.solve(mat,xz-a)
        if min(u,v,1-u-v) < -1e-10:
            continue
        y = float(np.array([1-u-v,u,v])@tri[i,:,1])
        if best is None or y>best["y_mm"]:
            normal = np.cross(tri[i,1]-tri[i,0],tri[i,2]-tri[i,0])
            best = dict(face=int(i),y_mm=y,abs_normal_y=float(abs(normal[1])/np.linalg.norm(normal)))
    if best is None:
        raise ValueError("No visible surface")
    return best


def nearest(tri, point, radius):
    # The opposite ray hit supplies an upper bound, so farther boxes cannot win.
    delta = np.maximum(tri.min(1)-point,point-tri.max(1))
    local = tri[(delta<=radius+1e-8).all(1)]
    closest = trimesh.triangles.closest_point(local,np.broadcast_to(point,(len(local),3)))
    return float(np.linalg.norm(closest-point,axis=1).min())


def study(export):
    prior = pixels.archive("workcell-instance-transfer-v1.json",PARENT)
    manifest = pixels.archive("workcell-reuse-001.json",pixels.labels.PARENT)
    source = scene(pixels.labels.ROOT/"complex-workcell-001.glb",manifest["source_sha256"])*1000
    target = scene(export,EXPORT)*1000
    rows = []
    for key,queries in rays(prior["cases"]).items():
        xz = np.array(key,dtype=float)
        a,b = hit(source,xz),hit(target,xz)
        gap = b["y_mm"]-a["y_mm"]
        if any(abs(q["signed_mm"]-gap)>1e-8 for q in queries):
            raise ValueError((xz,queries,gap))
        for item,other in ((a,target),(b,source)):
            point = np.array([xz[0],item["y_mm"],xz[1]])
            item["nearest_other_mm"] = nearest(other,point,abs(gap))
        rows.append(dict(xz_mm=xz.tolist(),queries=queries,signed_mm=gap,source=a,export=b))
    return dict(schema="daedalus.depth_witnesses.v1",parent_sha256=PARENT,rays=rows,
                scope="World XZ pixel centers deduplicated by rational coordinates. Depth is export "
                "minus source Y. Distances to opposite triangle surfaces are local, not global maxima.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
