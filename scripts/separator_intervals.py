"""Localize excess cable height by projecting clipped triangles onto X."""
from hashlib import sha256
import json
import math

from scripts.separator_envelope import DATA, SOURCE, DENSE_M, control, extremes, jackets

OPENING_MM = 6.4


def project(triangles,plane,sign):
    # Exclude mere tangency. Report the closure of each nonempty projection.
    spans = []
    for tri in triangles[(sign*(triangles[:,:,2]-plane)>0).any(axis=1)]:
        xs = []
        for i in range(3):
            a = tri[i]
            if sign*(a[2]-plane)<=0:
                continue
            xs.append(float(a[0]))
            for b in (tri[i-1],tri[(i+1)%3]):
                if sign*(b[2]-plane)<=0:
                    xs.append(float(a[0]+(b[0]-a[0])*(plane-a[2])/(b[2]-a[2])))
        spans.append((min(xs)*1000,max(xs)*1000))
    return spans


def union(spans):
    merged = []
    for a,b in sorted(spans):
        if merged and a<=merged[-1][1]:
            merged[-1][1] = max(merged[-1][1],b)
        else:
            merged.append([a,b])
    return merged


def study(blob, *, opening_mm=OPENING_MM):
    if not math.isfinite(opening_mm) or opening_mm<=0:
        raise ValueError("Expected a positive finite opening")
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest()!=SOURCE:
        raise ValueError("Changed frame reference")
    centers = {k:extremes(m,None)[:,2].mean() for k,m in jackets(source).items()}
    rows = {}
    spans = []
    for name,mesh in jackets(blob).items():
        rows[name] = {}
        for side,sign in (("below",-1),("above",1)):
            plane = centers[name]+sign*opening_mm/2000
            parts = union(project(mesh.triangles,plane,sign))
            rows[name][side] = parts
            spans.extend(parts)
    left,right = min(DENSE_M)*1000,max(DENSE_M)*1000
    all_x = union(spans)
    inner = [[max(a,left),min(b,right)] for a,b in all_x if b>=left and a<=right]
    total = sum(b-a for a,b in all_x)
    interior = sum(b-a for a,b in inner)
    return dict(schema="daedalus.separator_intervals.v1",source_sha256=SOURCE,
                candidate_sha256=sha256(blob).hexdigest(),opening_mm=opening_mm,
                cable_spans_mm=rows,union_mm=all_x,interior_union_mm=inner,
                interior_bounds_mm=[left,right],total_length_mm=total,
                interior_length_mm=interior,end_length_mm=total-interior,
                scope="Closures of X projections strictly outside the fixed Z guide. "
                      "Lengths count overlapping intervals once. No physical contact model.")


if __name__ == "__main__":
    print(json.dumps(study(control()),indent=2,allow_nan=False))
