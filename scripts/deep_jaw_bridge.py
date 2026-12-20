"""Detect finite front-plane closures missed by sparse jaw sections."""
import argparse
from fractions import Fraction as Q
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import deep_jaw_compare as compare

PARENT = "a6d973c0ffa47fd2ee36d7cb406fc3ecb393974994e5567bb1edb8299f21473b"


def arrangement(front, width):
    """Partition the axial span wherever a section endpoint can change order."""
    if width <= 0 or not len(front) or len(front) > 128:
        raise ValueError("Expected an open source and 1 to 128 front triangles")
    low,high = Q(-3,1000),Q(3,1000)
    marks = {low,high}
    triangles = []
    # Include both fixed aperture boundaries in the same edge arrangement.
    lines = {(low,high,Q(0),Q(0)),(low,high,Q(0),Q(width))}
    for tri in front:
        edges = []
        points = [(Q(float(v[0])),Q(float(v[2]))) for v in tri]
        for (x,z),(u,v) in zip(points,points[1:]+points[:1]):
            a,b = max(low,min(z,v)),min(high,max(z,v))
            if a >= b:
                continue
            m = (u-x)/(v-z)
            edge = (a,b,m,x-m*z)
            marks.update((a,b))
            lines.add(edge)
            edges.append(edge)
        triangles.append(edges)
    for (a,b,m,c),(d,e,n,f) in combinations(lines,2):
        if m != n:
            z = (f-c)/(m-n)
            if max(a,d) < z < min(b,e):
                marks.add(z)
    return triangles, sorted(marks)


def closures(front, width):
    triangles, levels = arrangement(front,width)
    closed = []
    for lo,hi in zip(levels,levels[1:]):
        z = (lo+hi)/2
        spans = []
        for edges in triangles:
            xs = [m*z+c for a,b,m,c in edges if a < z < b]
            if xs:
                spans.append((min(xs),max(xs)))
        end = Q(0)
        for a,b in sorted(spans):
            if a > end:
                break
            end = max(b,end)
        if end >= width:
            if closed and closed[-1][1] == lo:
                closed[-1][1] = hi
            else:
                closed.append([lo,hi])
    return [[float(a*1000),float(b*1000)] for a,b in closed]


def variant(mesh,width,fraction,center):
    candidate = mesh.subdivide()
    if fraction:
        patch = trimesh.creation.box(extents=[width*fraction,.0001,.0004])
        patch.apply_translation([width*center,.00005,.0015])
        candidate = trimesh.util.concatenate([candidate,patch])
    data = candidate.export(file_type="glb",include_normals=False)
    decoded = compare.decode(data)
    front = decoded.triangles[np.all(abs(decoded.triangles[:,:,1])<=1e-10,axis=1)]
    return data,front


def study(directory):
    parent = json.loads(compare.model.checked(compare.ROOT/"workcell-deep-jaw-compare-v1.json",PARENT))
    compare.bundle(directory,verify=True)
    rows = []
    for w in (1,2):
        blob = (directory/f"jaw-{w}um.glb").read_bytes()
        source = compare.measure(blob)
        if source != next(r["source"] for r in parent["results"] if r["source_um"] == w):
            raise ValueError("Source measurements changed")
        mesh = compare.decode(blob)
        width = float(np.float32(w*1e-6))
        for label,fraction in (("subdivision",0.),("partial",.5),("bridge",1.)):
            data,front = variant(mesh,width,fraction,fraction/2)
            intervals = closures(front,width)
            rows.append(dict(width_um=w,variant=label,metrics=compare.measure(data),
                             closed_z_mm=intervals,closed_length_mm=sum((b-a for a,b in intervals),0.)))
    return dict(schema="daedalus.deep_jaw_bridge.v1",parent_sha256=PARENT,span_mm=[-3,3],
                sections_m=list(compare.STATIONS),results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    print(json.dumps(study(parser.parse_args().directory),indent=2,sort_keys=True,allow_nan=False))
