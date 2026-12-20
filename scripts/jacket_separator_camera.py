"""Compare projected gap masks at the separator using the archived stereo rig."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.isolate_jacket_separator import DATA, ROOT, NAMES, triangles
from scripts.workcell_stereo_grid import scan, clip, PLANE

PLAN = "3eb93746cf0fe4648ca990b8d6a9a848b4cb452a96f83ceeefcfce59dfe13f71"
NX, NZ = 58, 46


def project(points,cam):
    return (points-cam)[...,[0,2]]*((cam[1]-PLANE)/(cam[1]-points[...,1]))[...,None]+cam[[0,2]]


def views(path, digest, n, *, border=0, offset_mm=(0.,0.)):
    dx,dz = offset_mm
    if not np.isfinite([dx,dz]).all():
        raise ValueError("Invalid lateral camera offset")
    if not isinstance(border,int) or not 0 <= border <= 8:
        raise ValueError("Expected zero to eight border pixels")
    if sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Changed camera control")
    model = trimesh.load_scene(path,process=False)
    if not set(NAMES).issubset(model.graph.nodes_geometry):
        raise ValueError("Missing separator cables")
    full = clip(model.to_mesh().triangles)
    cables = clip(np.concatenate([triangles(model,name) for name in NAMES]))
    if full[:,:,1].max() >= 1.240:
        raise ValueError("Mesh extends behind camera")
    for cz in (.0515,.0915):
        nominal = np.array([.575,1.240,cz])
        cam = nominal + np.array([dx,0.,dz])/1000
        uv = [project(tri,cam) for tri in (full,cables)]
        for gap,z in ((1,.0895),(4,.0625)):
            center = project(np.array([.50801,.765,z]),nominal)
            start = np.rint(center*10000).astype(int)-[NX//2,NZ//2]
            x,t = [(lo-border+(np.arange((size+1+2*border)*n)+.5)/n)*.0001 for lo,size in zip(start,(NX,NZ))]
            masks = []
            for faces in uv:
                overlap = ((faces.max(axis=1)>=[x[0],t[0]]) & (faces.min(axis=1)<=[x[-1],t[-1]])).all(axis=1)
                masks.append(scan(faces[overlap],x,t))
            if not np.array_equal(*masks):
                raise ValueError("Other geometry changes separator visibility")
            yield (cz,gap),masks[0]


def pixels(mask,n):
    if n<=0 or n%4 or mask.shape != ((NX+1)*n,(NZ+1)*n):
        raise ValueError("Expected quarter-pixel sampling with one guard pixel")
    for i in range(0,n,n//4):
        for j in range(0,n,n//4):
            area = mask[i:i+NX*n,j:j+NZ*n].reshape(NX,n,NZ,n).sum(axis=(1,3))
            yield area*2 >= n*n


def compare(before,after,n):
    counts = []
    for a,b in zip(pixels(before,n),pixels(after,n),strict=True):
        if any(m[:,[0,-1]].any() or not m[:,NZ//2].all() for m in (a,b)):
            raise ValueError("Gap outside fixed crop")
        if any(np.any((m[:,1:] != m[:,:-1]).sum(axis=1) != 2) for m in (a,b)):
            raise ValueError("Projected gap is disconnected")
        counts.append(dict(lost=int((a&~b).sum()),gained=int((b&~a).sum()),
                           source_min_px=int(a.sum(axis=1).min()),candidate_min_px=int(b.sum(axis=1).min())))
    return counts


def study(candidate=None,n=16):
    raw = (DATA/"workcell-web-400-stereo-pixels.json").read_bytes()
    if sha256(raw).hexdigest() != PLAN:
        raise ValueError("Changed stereo plan")
    plan = json.loads(raw)
    hashes = plan["sha256"]
    if candidate is None:
        path = ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb"
        digest = hashes["export"]
    else:
        path = candidate
        digest = sha256(path.read_bytes()).hexdigest()
    rows = []
    source = views(DATA/"complex-workcell-001.glb",hashes["source"],n)
    for (key,a),(other,b) in zip(source,views(path,digest,n),strict=True):
        if key != other:
            raise ValueError("Unpaired camera crops")
        rows.append(dict(camera_z_m=key[0],first_cable=key[1],phases=compare(a,b,n)))
    return dict(schema="daedalus.separator_camera.v1",plan_sha256=PLAN,source_sha256=hashes["source"],
                comparison="WEB 400" if candidate is None else "local",candidate_sha256=digest,
                subsamples_per_axis=n,pixel_pitch_mm=.1,crop_px=[NX,NZ],phase_fractions=plan["phase_fractions"],
                scope="X-major quarter-pixel shifts. Half-visible pixels pass. Full scene and four-cable "
                      "subsets agree at all sampled rays. Ideal binary visibility without optics or noise.",rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate",type=Path)
    parser.add_argument("--samples",type=int,choices=(4,8,16,32),default=16)
    args = parser.parse_args()
    print(json.dumps(study(args.candidate,args.samples),indent=2,allow_nan=False))
