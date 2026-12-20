"""Section-wise aperture and largest contiguous opening through registered front triangles."""
import argparse
from fractions import Fraction as Q
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from scripts import deep_jaw_bridge as bridge

PARENT = "5d4da0a07fb9875dad76b3f22f3d9227fe88a9ec32fdf8c8528679f28eec2d48"


def gaps(triangles, width, z):
    """Return affine gap widths for the current interval of fixed edge order."""
    def x(line):
        return line[0]*z+line[1]
    spans = []
    for triangle in triangles:
        edges = [(m,c) for a,b,m,c in triangle if a <= z <= b]
        if edges:
            spans.append((min(edges,key=x),max(edges,key=x)))
    end = (Q(0),Q(0))
    limit = (Q(0),Q(width))
    openings = []
    for left,right in sorted(spans,key=lambda pair:x(pair[0]))+[(limit,limit)]:
        left = min(left,limit,key=x)
        if x(left)>x(end):
            openings.append((left[0]-end[0],left[1]-end[1]))
        end = max(end,right,key=x)
        if x(end)>=width:
            break
    return openings


def minima(front, width):
    triangles, levels = bridge.arrangement(front,width)
    best = {}
    def record(lines,z):
        values = [m*z+c for m,c in lines]
        for label,val in (("total",sum(values,Q(0))),("widest",max(values,default=Q(0)))):
            if label not in best or val < best[label][0]:
                best[label] = val,z
    for z in levels:
        record(gaps(triangles,width,z),z)
    for lo,hi in zip(levels,levels[1:]):
        lines = gaps(triangles,width,(lo+hi)/2)
        # The upper envelope of widths can attain its minimum between mesh vertices.
        for (m,c),(n,f) in combinations(lines,2):
            if m != n:
                z = (f-c)/(m-n)
                if lo < z < hi:
                    record(lines,z)
    return {k:dict(width_um=float(v*10**6),z_mm=float(z*1000)) for k,(v,z) in best.items()}


def study(directory):
    compare = bridge.compare
    prior = json.loads(compare.model.checked(compare.ROOT/"workcell-deep-jaw-bridge-v1.json",PARENT))
    compare.bundle(directory,verify=True)
    rows = []
    for w in (1,2):
        mesh = compare.decode((directory/f"jaw-{w}um.glb").read_bytes())
        width = float(np.float32(w*1e-6))
        for name,fraction,center in (("subdivision",0.,0.),("partial",.5,.25),("centered",.5,.5),("bridge",1.,.5)):
            data,front = bridge.variant(mesh,width,fraction,center)
            metrics = compare.measure(data)
            if name != "centered":
                original, = [r for r in prior["results"] if r["width_um"]==w and r["variant"]==name]
                if metrics != original["metrics"]:
                    raise ValueError("Prior jaw control changed")
            rows.append(dict(width_um=w,variant=name,metrics=metrics,minima=minima(front,width)))
    return dict(schema="daedalus.deep_jaw_passage.v1",parent_sha256=PARENT,span_mm=prior["span_mm"],results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
