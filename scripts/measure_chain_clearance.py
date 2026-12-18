"""Minimum distance in mm between disjoint triangulated rings of the verified chain."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from trimesh.triangles import closest_point

from scripts.check_chain_links import verify
from scripts.prepare_interlocked_chain import shells


def closest_features(a,b):
    """Vertex/face and interior edge/edge candidates for paired disjoint triangles."""
    best = np.inf
    witness = None

    def consider(p,q):
        nonlocal best, witness
        distance = np.linalg.norm(p-q,axis=1)
        i = distance.argmin()
        if distance[i] < best:
            best = float(distance[i])
            witness = [v[i].tolist() for v in (p,q)]

    for i in range(3):
        p,q = a[:,i],b[:,i]
        consider(p,closest_point(b,p))
        consider(closest_point(a,q),q)
        u = a[:,(i+1)%3]-p
        for j in range(3):
            q = b[:,j]
            v = b[:,(j+1)%3]-q
            normal = np.cross(u,v)
            det = np.sum(normal**2,axis=1)
            # Parallel edges attain the minimum at an endpoint as well.
            s = np.sum(np.cross(q-p,v)*normal,axis=1)
            t = np.sum(np.cross(q-p,u)*normal,axis=1)
            valid = (s>0)&(s<det)&(t>0)&(t<det)
            if valid.any():
                consider(p[valid]+u[valid]*(s[valid]/det[valid])[:,None],
                         q[valid]+v[valid]*(t[valid]/det[valid])[:,None])
    return dict(gap_mm=best,witness_mm=witness)


def gap(left,right):
    a,b = left.triangles*1000,right.triangles*1000
    upper = cKDTree(right.vertices*1000).query(left.vertices*1000)[0].min()
    ca,cb = a.mean(axis=1),b.mean(axis=1)
    ra,rb = [np.linalg.norm(t-c[:,None],axis=2).max(axis=1) for t,c in ((a,ca),(b,cb))]
    # Centroid balls contain every point in each triangle.
    hits = cKDTree(cb).query_ball_point(ca,upper+ra+rb.max()+1e-9)
    i = np.repeat(np.arange(len(a)),[len(h) for h in hits])
    j = np.concatenate(hits).astype(int)
    keep = np.linalg.norm(ca[i]-cb[j],axis=1)<=upper+ra[i]+rb[j]+1e-9
    return closest_features(a[i[keep]],b[j[keep]])


def measure(path,digest):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Changed chain")
    parts = shells(path)
    proof = verify(parts,refine=True)
    rows = [dict(pair=[i,i+1],**gap(a,b)) for i,(a,b) in enumerate(zip(parts,parts[1:]))]
    minimum = min(r["gap_mm"] for r in rows)
    if minimum < proof["minimum_gap_bound_mm"] or any(
            (b.bounds[0,0]-a.bounds[1,0])*1000<=minimum
            for i,a in enumerate(parts) for b in parts[i+2:]):
        raise ValueError("Separation bound failed")
    return dict(sha256=digest,minimum_mm=minimum,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",type=Path)
    args = parser.parse_args()
    data = Path("docs/physical_ai")
    reference = json.loads((data/"chain-web-613.json").read_text())
    results = dict(source=measure(data/"interlocked-chain-001.glb",reference["source_sha256"]))
    if args.export:
        results["export"] = measure(args.export,reference["sha256"])
    print(json.dumps(results,indent=2,allow_nan=False))
