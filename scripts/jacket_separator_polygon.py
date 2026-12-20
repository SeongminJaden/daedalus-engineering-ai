"""Integrate the projected triangle union for the second camera at gap 1–2."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.jacket_separator_camera import DATA, ROOT, NX, NZ, project, clip, trimesh

CONTROLS = {16:"84a9cd277df95233b6e4510023efbd4134a433b7cc3ee147436926674235a0ae",
            32:"f068d363605dcdaa82b4bc59b17c7bf6346b6c30c21d16e0d7ce3c3ddff181e5"}


def integrate(uv):
    """Partition at edge endpoints, edge crossings and all crop boundaries."""
    phases = np.arange(16)/16
    keep = ((uv.max(axis=1)>=0)&(uv.min(axis=1)<=[NX+1,NZ+1])).all(axis=1)
    faces = uv[keep]
    if len(faces)>1000:
        raise ValueError("Crop exceeds local intersection budget")
    a = faces.reshape(-1,2)
    b = np.roll(faces,1,axis=1).reshape(-1,2)
    valid = a[:,0]!=b[:,0]
    lo,hi = np.minimum(a[:,0],b[:,0])[valid],np.maximum(a[:,0],b[:,0])[valid]
    slope = (b[valid,1]-a[valid,1])/(b[valid,0]-a[valid,0])
    base = a[valid,1]-slope*a[valid,0]
    knots = [phases,NX+phases,lo,hi]
    for i,m in enumerate(slope):
        other = np.flatnonzero((slope[:i]!=m)&(lo[:i]<hi[i])&(hi[:i]>lo[i]))
        x = (base[other]-base[i])/(m-slope[other])
        knots.append(x[(x>lo[i])&(x<hi[i])&(x>lo[other])&(x<hi[other])])
        if m:
            x = (np.r_[phases,NZ+phases]-base[i])/m
            knots.append(x[(x>lo[i])&(x<hi[i])])
    xs = np.unique(np.concatenate(knots))
    xs = xs[(xs>=0)&(xs<=NX+phases[-1])]
    total = np.zeros((16,16))
    for left,right in zip(xs[:-1],xs[1:]):
        mid = (left+right)/2
        active = (mid>lo)&(mid<hi)
        edges = np.flatnonzero(valid)[active]//3
        z = slope[active]*mid+base[active]
        low,high = np.full(len(faces),np.inf),np.full(len(faces),-np.inf)
        np.minimum.at(low,edges,z)
        np.maximum.at(high,edges,z)
        # With edge order fixed, clipped union length is affine on this slab.
        end = phases.copy()
        blocked = np.zeros(16)
        for i in np.argsort(low):
            if high[i]>low[i]:
                top = np.minimum(high[i],phases+NZ)
                blocked += np.maximum(0,top-np.maximum(end,low[i]))
                end = np.maximum(end,top)
        total[(mid>=phases)&(mid<NX+phases)] += (right-left)*(NZ-blocked)
    return total


def projected_crops(path,digest,offsets,camera_z,*,gap_z=.0895):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Changed geometry")
    tri = clip(trimesh.load_scene(path,process=False).to_mesh().triangles)
    nominal = np.array([.575,1.240,camera_z])
    if tri[:,:,1].max()>=nominal[1]:
        raise ValueError("Camera behind geometry")
    start = np.rint(project(np.array([.50801,.765,gap_z]),nominal)*10000)-[NX//2,NZ//2]
    test = np.ones((16,16),dtype=bool)
    test[::4,::4] = False
    for dx,dz in offsets:
        cam = nominal+np.array([dx,0.,dz])/1000
        uv = project(tri,cam)*10000-start
        yield (dx,dz),uv,integrate(uv)[test]


def inspect(path,digest,offsets,limit,*,camera_z=.0915):
    rows = []
    for (dx,dz),_,values in projected_crops(path,digest,offsets,camera_z):
        rows.append(dict(offset_xz_mm=[dx,dz],area_px2=[float(values.min()),float(values.max())],
                         alerts=int((values<limit).sum()),nearest_limit_px2=float(abs(values-limit).min())))
    return rows


def study(candidate=None):
    controls = {}
    for n,digest in CONTROLS.items():
        raw = (DATA/f"jacket-separator-position{'-32' if n==32 else ''}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed sampled camera baseline")
        controls[n] = json.loads(raw)
    base = controls[16]
    limit = base["views"][2]["limit_px2"]
    offsets = [r["offset_xz_mm"] for r in base["rows"]]
    path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb" if candidate is None else candidate
    digest = base["candidate_sha256"] if candidate is None else sha256(path.read_bytes()).hexdigest()
    out = dict(schema="daedalus.separator_polygon.v1",controls_sha256=list(CONTROLS.values()),
               candidate_sha256=digest,comparison="WEB 400" if candidate is None else "local",
               limit_px2=limit,phases=240,scope="Floating-point projected area of gap 1–2 at nominal camera Z "
               "91.5 mm. Fixed crop and threshold. Ideal visibility without pixel sampling or lens blur.")
    for key,file,sha in (("source",DATA/"complex-workcell-001.glb",base["source_sha256"]),("candidate",path,digest)):
        rows = inspect(file,sha,offsets,limit)
        if candidate is None or key=="source":
            for n,archive in controls.items():
                for r,c in zip(rows,archive["rows"],strict=True):
                    if r["offset_xz_mm"]!=c["offset_xz_mm"]:
                        raise ValueError("Offset mismatch")
                    r[f"alerts_{n}"] = c[key+"_alerts"][2]
        out[key] = rows
    return out


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
