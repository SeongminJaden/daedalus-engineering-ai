"""Continuous surface contact for a rigid inspection tip translated above the harness."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bin_rim_sweep import clip
from scripts.workcell_stereo import ROOT, scene

START, END = .025, 1.125
SPEED = .25
HALF_X = .001


def contacts(triangles, z, bottom, *, margins=(0., 0., 0.)):
    """Clip each triangle to the tip's YZ slab, then expand by the axial half-length."""
    dx, dy, dz = margins
    half = HALF_X+dx
    if not np.isfinite(margins).all() or min(half, .005+dy, .002+dz) <= 0:
        raise ValueError("Invalid tip envelope")
    bounds = ((1,bottom-dy,bottom+.010+dy),(2,z-.002-dz,z+.002+dz))
    keep = np.ones(len(triangles),bool)
    for axis,lo,hi in ((0,START-half,END+half),*bounds):
        keep &= (triangles[:,:,axis].min(axis=1)<=hi)&(triangles[:,:,axis].max(axis=1)>=lo)
    spans=[]
    for poly in triangles[keep]:
        for axis,lo,hi in bounds:
            poly=clip(clip(poly,axis,lo,1),axis,hi,-1)
        if len(poly):
            a=max(START,poly[:,0].min()-half)
            b=min(END,poly[:,0].max()+half)
            if a<=b:
                spans.append((a,b))
    merged=[]
    for a,b in sorted(spans):
        if not merged or a>merged[-1][1]+1e-12:
            merged.append([a,b])
        else:
            merged[-1][1]=max(b,merged[-1][1])
    return [[float((v-START)/SPEED) for v in pair] for pair in merged]


def missed(intervals,period):
    return sum(np.ceil(a/period-1e-10)*period>b+1e-12 for a,b in intervals)


def isolate(path):
    model=trimesh.load_scene(path,process=False)
    pose,key=model.graph["cable-2"]
    jacket=model.geometry[key].copy().apply_transform(pose)
    low,high=np.array([.024,0,.083]),np.array([1.126,1,.087])
    v=jacket.vertices
    mask=((v>=low)&(v<=high)).all(axis=1)
    peak=v[mask][v[mask,1].argmax()]
    vertices=jacket.triangles
    # For each tested height the entire jacket lies below the box top.
    return dict(vertex_m=peak.tolist(),rows=[
        dict(bottom_m=h,intervals_s=contacts(vertices,.085,h)) for h in (.77005,.77010,.77015,.77020,.77025,.77030)])


def study(export):
    inventory=json.loads((ROOT/"workcell-web-400-cable-distance.json").read_text())
    hashes={k:inventory[k]["sha256"] for k in ("source","export")}
    rows=[]
    isolated={}
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        tri=scene(path,hashes[key])
        isolated[key]=isolate(path)
        # Only faces crossing the combined sweep volume can contribute.
        tri=tri[(tri[:,:,1].max(axis=1)>=.7699)&(tri[:,:,2].max(axis=1)>=.038)]
        for clearance in (-100,100,500):
            lanes=[]
            for i in range(8):
                spans=contacts(tri,.103-i*.009,.770+clearance*1e-6)
                lanes.append(dict(cable=i,intervals_s=spans,missed_20ms=int(missed(spans,.020)),
                                  missed_5ms=int(missed(spans,.005))))
            if clearance==100 and isolated[key]["rows"][1]["intervals_s"]!=lanes[2]["intervals_s"]:
                raise ValueError("Cable alone does not reproduce full-scene contact")
            rows.append(dict(model=key,nominal_clearance_um=clearance,lanes=lanes))
    return dict(sha256=hashes,isolated=isolated,x_range_m=[START,END],speed_m_s=SPEED,tip_xyz_mm=[2,10,4],rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2))
