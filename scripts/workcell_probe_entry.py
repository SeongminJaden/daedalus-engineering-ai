"""Enclose lane 2 contact by segment separation and per-face convexity."""
import argparse
import json
from pathlib import Path

import numpy as np
from trimesh.triangles import closest_point

from scripts.workcell_probe_continuous import ROOT, RADIUS, archive, inputs, route, scene

PARENT = "000539b79774a312c43ff44027b38c3aaf46b189d755649c141aa8d88038005f"
EPS = 1e-9


def classify(tri, start, end, depth_limit=21):
    if start[1:] != end[1:] or start[0]>=end[0]:
        raise ValueError("Expected increasing X")
    delta = np.maximum(tri.min(axis=1)-end,start-tri.max(axis=1))
    faces = tri[np.linalg.norm(delta.clip(min=0),axis=1)<=RADIUS+EPS]
    y,z = start[1:]
    stack = [(start[0],end[0],0,faces)]
    runs = []
    splits = 0
    while stack:
        a,b,depth,t = stack.pop()
        if len(t):
            center = np.array([(a+b)/2,y,z])
            vec = center-closest_point(t,np.broadcast_to(center,(len(t),3)))
            length = np.linalg.norm(vec,axis=1)
            normal = vec/np.maximum(length[:,None],EPS)
            # Project the entire segment and triangle on the same unit direction.
            bound = np.einsum("ijk,ik->ij",center-t,normal).min(axis=1)-abs(normal[:,0])*(b-a)/2
            if not np.isfinite(bound).all():
                raise ValueError("Invalid projection")
            t = t[bound<=RADIUS+EPS]
        if not len(t):
            status = "clear"
        else:
            inside = np.ones(len(t),dtype=bool)
            for x in (a,b):
                c = np.array([x,y,z])
                points = closest_point(t,np.broadcast_to(c,(len(t),3)))
                inside &= np.linalg.norm(c-points,axis=1)<RADIUS-EPS
            if inside.any():
                status = "contact"
            elif depth==depth_limit:
                status = "unresolved"
            else:
                splits += 1
                mid = (a+b)/2
                stack.extend([(mid,b,depth+1,t),(a,mid,depth+1,t)])
                continue
        if runs and runs[-1]["status"]==status:
            runs[-1]["end_mm"] = b
        else:
            runs.append(dict(start_mm=a,end_mm=b,status=status))
    return dict(candidate_faces=len(faces),splits=splits,runs=runs)


def study(export):
    prior = archive("workcell-web-400-probe-continuous.json",PARENT)
    lanes = archive("workcell-web-400-probe-lanes.json",prior["parent_sha256"])
    sweep,_ = inputs()
    (start,end), = [(a,b) for i,k,a,b in route() if i==2 and k=="scan"]
    cases = {}
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = scene(path,sweep["sha256"][key])*1000
        result = classify(tri,start,end)
        hits = lanes["cases"][key][2]["runs_x_mm"]
        for x in range(start[0],end[0]+1):
            expected = "contact" if any(a<=x<=b for a,b in hits) else "clear"
            if not any(r["start_mm"]<=x<=r["end_mm"] and r["status"]==expected for r in result["runs"]):
                raise ValueError("Station mismatch")
        cases[key] = result
    return dict(schema="daedalus.probe_entry.v1",parent_sha256=PARENT,cases=cases,
                depth_limit=21,scope="Nominal lane 2 ball sweep, floating point. Unresolved "
                "boundary intervals do not establish the number of crossings inside them.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
