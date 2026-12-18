"""Verify cycles and disjoint tube bounds against the authored ring centres in mm."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.prepare_interlocked_chain import shells


def tube(mesh, i, pitch):
    xyz = mesh.vertices*1000 - [pitch*i,0,0]
    planar = xyz[:,[0,1+i%2]]
    radius = np.linalg.norm(planar,axis=1)
    if radius.min() <= 0:
        raise ValueError("Ring crosses its polar axis")
    angle = np.arctan2(planar[:,1],planar[:,0])
    edges = mesh.edges_unique
    diff = angle[edges[:,1]]-angle[edges[:,0]]
    wraps = np.rint(diff/(2*np.pi)).astype(int)
    span = np.max(abs(diff-2*np.pi*wraps))
    if span >= np.pi/2:
        raise ValueError("Angular extent too large")
    # Lift polar angles to the real line. A unit inconsistency closes a
    # graph cycle that winds once around the authored centre circle.
    graph = [[] for _ in angle]
    for (a,b),w in zip(edges,wraps,strict=True):
        graph[a].append((b,w))
        graph[b].append((a,-w))
    offsets = {0:0}
    queue = [0]
    winds = False
    while queue:
        a = queue.pop()
        for b,w in graph[a]:
            v = offsets[a]+w
            if b not in offsets:
                offsets[b] = v
                queue.append(b)
            elif abs(offsets[b]-v)==1:
                winds = True
    if not winds or len(offsets)!=len(angle):
        raise ValueError("Missing connected winding cycle")
    # In each triangle the interpolated radius exceeds the actual radius
    # by at most the sagitta of the widest sector at maximum radius.
    return float(np.hypot(radius-15,xyz[:,2-i%2]).max()+radius.max()*(1-np.cos(span/2)))


def verify(parts,pitch=25.6,*,refine=False):
    if len(parts)!=12 or not 15<pitch<30:
        raise ValueError("Expected twelve overlapping reference circles")
    if any(not m.is_volume or m.euler_number!=0 for m in parts):
        raise ValueError("Invalid closed ring")
    bounds = [tube(m.subdivide() if refine else m,i,pitch) for i,m in enumerate(parts)]
    gaps = []
    for i,a in enumerate(bounds):
        for j in range(i+1,len(parts)):
            # Orthogonal neighbours attain their minimum at the inner
            # axial tips. More distant rings separate along X alone.
            d = 30-pitch if j==i+1 else (j-i)*pitch-30
            gaps.append(d-a-bounds[j])
    if min(gaps)<=0:
        raise ValueError("Tube separation unresolved")
    return dict(midpoint_subdivision=refine,pairs=len(gaps),linked_neighbors=len(parts)-1,
                max_tube_mm=max(bounds),minimum_gap_bound_mm=min(gaps))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--refine",action="store_true",help="Bisect every edge once without smoothing")
    args = parser.parse_args()
    print(json.dumps(verify(shells(args.path),refine=args.refine),indent=2))
