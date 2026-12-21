"""Bracket nominal scan minima by adaptive subdivision of the center path."""
import argparse
import json
from pathlib import Path

import numpy as np
from trimesh.triangles import closest_point

from scripts.workcell_probe_lanes import ROOT, archive, inputs, route, scene
from scripts.workcell_probe_local import RADIUS

PARENT = "3d2c4f9135ee8027ef9005c5d797319ebbf0b8c1de9aef6201b05cac0bed005f"


def bracket(tri, start, end, seed_x, tol=.001, max_depth=21):
    low,high = tri.min(axis=1),tri.max(axis=1)
    a,b = sorted([start[0],end[0]])
    y,z = start[1:]
    if start[1:] != end[1:] or not a<=seed_x<=b or tol<=0:
        raise ValueError("Expected an axial segment and on-path seed")
    center = np.array([seed_x,y,z])
    d = np.linalg.norm(np.maximum(0,np.maximum(low-center,center-high)),axis=1)
    near = np.flatnonzero(d<=RADIUS+1)
    def distance(ids,c):
        points = closest_point(tri[ids],np.broadcast_to(c,(len(ids),3)))
        value = float(np.linalg.norm(points-c,axis=1).min()-RADIUS)
        if not np.isfinite(value):
            raise ValueError("Nonfinite mesh distance")
        return value
    best = distance(near,center)
    if best>=1:
        raise ValueError("Seed exceeds search envelope")
    witness = seed_x
    stack = [(a,b,0,np.arange(len(tri)))]
    floor = best
    unresolved = []
    splits = 0
    evaluations = len(near)
    while stack:
        left,right,depth,ids = stack.pop()
        delta = np.maximum(low[ids]-[right,y,z],[left,y,z]-high[ids])
        bounds = np.linalg.norm(delta.clip(min=0),axis=1)-RADIUS
        keep = bounds<best-tol
        if not keep.any():
            floor = min(floor,float(bounds.min()))
            continue
        floor = min(floor,float(bounds[~keep].min(initial=np.inf)))
        ids = ids[keep]
        mid = (left+right)/2
        gap = distance(ids,np.array([mid,y,z]))
        evaluations += len(ids)
        if gap<best:
            best,witness = gap,mid
        lower = max(float(bounds[keep].min()),gap-(right-left)/2)
        if lower>=best-tol:
            floor = min(floor,lower)
        elif depth>=max_depth:
            unresolved.append([left,right,lower])
            floor = min(floor,lower)
        else:
            splits += 1
            stack.extend([(left,mid,depth+1,ids),(mid,right,depth+1,ids)])
    return dict(lower_mm=floor,upper_mm=best,witness_x_mm=witness,
                splits=splits,face_evaluations=evaluations,unresolved=unresolved)


def study(export):
    prior = archive("workcell-web-400-probe-lanes.json",PARENT)
    sweep,_ = inputs()
    cases = {}
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = scene(path,sweep["sha256"][key])*1000
        rows = []
        for i,kind,start,end in route():
            if kind!="scan" or i==2:
                continue
            seed = prior["cases"][key][i]
            result = bracket(tri,start,end,seed["min_x_mm"])
            if result["upper_mm"]>seed["min_gap_mm"]+1e-9:
                raise ValueError("Sampled minimum lost")
            rows.append(dict(lane=i,**result))
        cases[key] = rows
    return dict(schema="daedalus.probe_continuous.v1",parent_sha256=PARENT,cases=cases,
                tolerance_mm=.001,scope="Floating-point nominal sphere scans except lane 2. "
                "No transfers, supports, positioning error or physical measurements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
