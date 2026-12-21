"""Trace the WEB 400 lip depression toward the bore without counting background steps."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import label

from scripts.workcell_bushing_patch import pixels, EXPORT, normalize

PARENT = "53e0e03834d7d6e5d64464594ed19d3a278e064033c659cb5c9291e855fe5031"
SITE = "bushing-3-2"


def grid(n):
    x,z = np.meshgrid(8.1+(np.arange(8*n)+.5)/n,-6+(np.arange(10*n)+.5)/n)
    return np.stack([x,z],axis=-1)


def analyze(n,source,target):
    xz = grid(n)
    shape = xz.shape[:2]
    y,owner = source
    depth,other = target
    visible = owner==SITE
    if np.any(owner[~visible]!="bin-3") or np.any(y[visible]<785.9999):
        raise ValueError("Unexpected source occlusion or chamfer")
    retained = visible & (other==SITE)
    lip = visible & (abs(y-787.)<.0001)
    chamfer = visible & ~lip
    delta = depth-y
    depressed = retained & (delta<-.5)
    ids,count = label(depressed.reshape(shape))
    seeds = depressed & (xz[:,:,0].ravel()>11.1)
    seed_ids = np.unique(ids.ravel()[seeds])
    if len(seed_ids)!=1:
        raise ValueError("Expected one component from the previous rectangle")
    region = ids==seed_ids[0]
    points = xz[region]
    def cells(mask):
        return int(np.count_nonzero(mask))
    return dict(pitch_mm=1/n,lip=cells(lip),chamfer=cells(chamfer),bore=cells(~visible),
                lost=cells(visible & ~retained),gained=cells(~visible & (other==SITE)),
                components=int(count),seed_count=cells(seeds),region_cells=cells(region),
                region_area_mm2=cells(region)/n**2,lip_cells=cells(region.ravel() & lip),
                chamfer_cells=cells(region.ravel() & chamfer),
                touches_edge=bool(region[[0,-1]].any() or region[:,[0,-1]].any()),
                centers_xz_bounds_mm=[points.min(axis=0).tolist(),points.max(axis=0).tolist()],
                lowest_delta_mm=float(delta[region.ravel()].min()))


def study(export):
    prior = pixels.archive("workcell-bushing-patch-v1.json",PARENT)
    manifest = pixels.archive("workcell-reuse-001.json",pixels.labels.PARENT)
    point, = [(name,x-.014,z) for name,x,z in pixels.labels.sites() if name==SITE]
    sizes = (10,20,40)
    offsets = np.concatenate([grid(n).reshape(-1,2) for n in sizes])/1000
    views = []
    for path,digest in ((pixels.labels.ROOT/"complex-workcell-001.glb",manifest["source_sha256"]),
                        (export,EXPORT)):
        raw = path.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Wrong scene")
        y,owner = pixels.labels.sample(pixels.labels.load(raw),points=[point],offsets=offsets)
        if not np.isfinite(y).all():
            raise ValueError("Unexpected empty ray")
        views.append((y[0]*1000,normalize(owner[0])))
    rows = []
    start = 0
    for n in sizes:
        end = start+80*n*n
        rows.append(analyze(n,*[(y[start:end],o[start:end]) for y,o in views]))
        start = end
    if rows[0]["seed_count"]!=prior["rows"][-1]["sites"][SITE]["below"]:
        raise ValueError("Original patch was not reproduced")
    return dict(schema="daedalus.bushing_edge.v1",parent_sha256=PARENT,site=SITE,rows=rows,
                scope="Source surface classes. A bore ray first hits another object. Only pairs "
                "retaining the bushing label contribute to the four-connected depth loss above "
                "0.5 mm. Counts describe sampled cells, not continuous surface area.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
