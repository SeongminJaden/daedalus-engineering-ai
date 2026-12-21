"""Finite, square overhead pixel footprints at the independent bench check."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_gap as gap

PARENT = "a2879b9f982c3b8b177cb8d33657cbc442d30a306ad0ea04f8e23fde4a0199e2"


def crossing(mesh,center,width):
    # Clip to the Z span first so the X margin is local to this footprint.
    hits = []
    for tri in mesh.triangles:
        poly = gap.clip(tri,2,center[1]-width/2,1)
        if len(poly):
            hits.extend(gap.clip(poly,2,center[1]+width/2,-1))
    if not hits:
        raise ValueError("Missing roller at reference")
    horizontal = np.asarray(hits)[:,0]-center[0]
    if horizontal.min()<=0<=horizontal.max():
        raise ValueError("Center projection overlaps the roller")
    return float(np.min(abs(horizontal))-width/2)


def sample(parts,top,center,width,n):
    grid = width*((np.arange(n)+.5)/n-.5)
    x,z = np.meshgrid(center[0]+grid,center[1]+grid)
    y,owners = gap.first_hits(parts,1,1,x,z)
    if not np.isfinite(y).all() or np.any(y<top-1e-10):
        raise ValueError("Missing reference surface")
    return dict(n=n,roller_fraction=float(np.mean(owners!="bench")),
                mean_bias_mm=float(np.mean(y-top)*1000),median_bias_mm=float(np.median(y-top)*1000))


def measure(path,digest):
    parts,rollers,top = gap.window(path,digest)
    # Exclude triangles whose projected bounds miss the entire measurement window.
    local = []
    for name,m in parts:
        tri = m.triangles[:,:,[0,2]]
        keep = ((tri.min(axis=1)<=gap.CENTER+gap.LIMIT)&(tri.max(axis=1)>=gap.CENTER-gap.LIMIT)).all(axis=1)
        if keep.any():
            local.append((name,m.submesh([keep],append=True,repair=False)))
    rows = []
    for dx,dz,width in product((-3.5,3.5),(-3.5,0.,3.5),(2.,3.,4.)):
        center = gap.CENTER+np.array([dx,dz])/1000
        margin = min(crossing(m,center,width/1000) for _,m in rollers)
        samples = [sample(local,top,center,width/1000,n) for n in (32,128)]
        rows.append(dict(dx_mm=dx,dz_mm=dz,width_mm=width,edge_margin_mm=1000*margin,
                         clear=margin>0,samples=samples))
    return rows


def study(directory):
    root = gap.fault.tilt.prior.ROOT
    if sha256((root/"workcell-pin-gap-v1.json").read_bytes()).hexdigest()!=PARENT:
        raise ValueError("Changed gap study")
    label = json.loads((root/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    return dict(schema="daedalus.pin_aperture.v1",parent_sha256=PARENT,
                source=measure(directory/"workcell.glb",label["source_sha256"]),
                export=measure(directory/"workcell_glb.low.glb",label["export_sha256"]),
                scope="Projected edge margins include contact. Only strictly positive margins are clear. "
                "Mean and median summarize uniformly spaced square subrays relative to each bench top. "
                "No physical sensor response or blur model.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
