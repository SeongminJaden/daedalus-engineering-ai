"""Bound fixed and jointly translated Z guides on the piecewise planar mesh."""
from hashlib import sha256
import json

import numpy as np

from scripts.separator_frame import DATA, SOURCE, jackets
from scripts.separator_guide import DENSE_M, control


def extremes(mesh,span):
    # A linear coordinate on a clipped triangle attains extrema at polygon vertices.
    v = mesh.vertices[np.unique(mesh.faces)]
    points = [v]
    if span is not None:
        left,right = span
        points = [v[(v[:,0]>=left)&(v[:,0]<=right)]]
        a,b = mesh.vertices[mesh.edges_unique].transpose(1,0,2)
        for x in span:
            hit = ((a[:,0]<x)&(b[:,0]>x))|((a[:,0]>x)&(b[:,0]<x))
            i,j = a[hit],b[hit]
            points.append(i+(j-i)*((x-i[:,0])/(j[:,0]-i[:,0]))[:,None])
    p = np.concatenate(points)
    if not len(p):
        raise ValueError("No geometry in guide span")
    return p[[p[:,2].argmin(),p[:,2].argmax()]]


def study(blob):
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest()!=SOURCE:
        raise ValueError("Changed frame reference")
    centers = {k:extremes(m,None)[:,2].mean() for k,m in jackets(source).items()}
    meshes = jackets(blob)

    def bounds(span):
        points = []
        for name,mesh in meshes.items():
            for x,y,z in extremes(mesh,span):
                points.append(dict(cable=name,x_m=float(x),y_m=float(y),z_m=float(z),
                                   relative_z_mm=float((z-centers[name])*1000)))
        bottom = min(points,key=lambda p:p["relative_z_mm"])
        top = max(points,key=lambda p:p["relative_z_mm"])
        low,high = bottom["relative_z_mm"],top["relative_z_mm"]
        return dict(span_m=span,bottom=bottom,top=top,fixed_required_mm=2*max(-low,high),
                    shared_required_mm=high-low,shared_optimal_offset_mm=(high+low)/2)

    return dict(schema="daedalus.separator_envelope.v1",source_sha256=SOURCE,
                candidate_sha256=sha256(blob).hexdigest(),reference_z_m=centers,
                interior=bounds((min(DENSE_M),max(DENSE_M))),entire_mesh=bounds(None),
                scope="Fixed Z planes centered at each source jacket's global mid-height. "
                      "All triangle surfaces, unrestricted Y, no account of compliance or missing material.")


if __name__ == "__main__":
    print(json.dumps(study(control()),indent=2,allow_nan=False))
