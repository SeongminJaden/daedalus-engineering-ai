"""Map a common patch of the planar lip on all workcell bushings."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import label

from scripts.workcell_depth_witnesses import pixels, EXPORT
from scripts.workcell_instance_transfer import normalize

PARENT = "92eb98b15ffa3f1621c896ce5680667532e0c44c1ec9f88a8747d51fde38748e"


def grid(n):
    x,z = np.meshgrid(11.1+(np.arange(n)+.5)*5/n,-6+(np.arange(2*n)+.5)*5/n)
    return np.column_stack((x.ravel(),z.ravel()))


def summarize(delta,n):
    mask = (delta<-.5).reshape(2*n,n)
    ids,count = label(mask)
    largest = None
    if count:
        sizes = np.bincount(ids.ravel())[1:]
        region = ids==1+np.argmax(sizes)
        largest = dict(cells=int(sizes.max()),area_mm2=float(sizes.max()*(5/n)**2),
                       touches_edge=bool(region[[0,-1]].any() or region[:,[0,-1]].any()))
    if largest:
        largest["centers_xz_mm"] = grid(n)[region.ravel()].round(6).tolist()
    return dict(min_mm=float(delta.min()),max_mm=float(delta.max()),below=int(mask.sum()),
                above=int((delta>.5).sum()),components=int(count),largest=largest)


def study(export):
    prior = pixels.archive("workcell-depth-witnesses-v1.json",PARENT)
    manifest = pixels.archive("workcell-reuse-001.json",pixels.labels.PARENT)
    points = [(name,x-.014,z) for name,x,z in pixels.labels.sites() if name.startswith("bushing-")]
    names = np.array([p[0] for p in points])
    sizes = (25,50)
    offsets = np.vstack([grid(n) for n in sizes])/1000
    depths = []
    for path,digest in ((pixels.labels.ROOT/"complex-workcell-001.glb",manifest["source_sha256"]),
                        (export,EXPORT)):
        raw = path.read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed scene")
        y,owner = pixels.labels.sample(pixels.labels.load(raw),points=points,offsets=offsets)
        if not np.all(normalize(owner)==names[:,None]) or not np.isfinite(y).all():
            raise ValueError("Off-patch hit")
        depths.append(y*1000)
    if not np.allclose(depths[0],787.,rtol=0,atol=.0001):
        raise ValueError("Source lip is not planar")
    rows = []
    ref = names.tolist().index("bushing-3-2")
    origin = np.array(points[ref][1:])*1000
    witnesses = [np.array(r["xz_mm"])-origin for r in prior["rays"] if r["queries"][0]["site"]==names[ref]]
    for n,changes in zip(sizes,np.split(depths[1]-depths[0],[2*sizes[0]**2],axis=1)):
        cases = {name:summarize(d,n) for name,d in zip(names,changes,strict=True)}
        ids,_ = label((changes[ref]<-.5).reshape(2*n,n))
        nearest = [int(ids.flat[np.linalg.norm(grid(n)-w,axis=1).argmin()]) for w in witnesses]
        rows.append(dict(pitch_mm=5/n,sites=cases,witness_components=nearest))
    return dict(schema="daedalus.bushing_patch.v1",parent_sha256=PARENT,export_sha256=EXPORT,rows=rows,
                scope="Local X 11.1 to 16.1 mm, Z -6 to 4 mm. Cell centers, four-connected depths "
                "below -0.5 mm. Signed export minus input Y. Sampled area within the patch only.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
