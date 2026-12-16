"""Refine the reversed-leg slab by coupling horizontal contraction to vertical drop."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_travel import center,rest_time
from scripts.check_return_contact import position


def corner_envelope(peak):
    """Necessary radial projection and tilt displacement for any slab intersection."""
    radius = math.hypot(4000,4000)
    tilt = math.radians(2)
    # (drop - 100 cos(t))/sin(t) decreases up to 2° at these heights.
    projection = (880-peak-100*math.cos(tilt))/math.sin(tilt)
    inner = math.sqrt(projection**2-4000**2)
    min_tilt = math.asin((880-peak-100)/radius)
    depth = 880-peak-radius*math.sin(tilt)
    minimum = projection*(1-math.cos(min_tilt))+depth*math.sin(min_tilt)
    maximum = radius*(1-math.cos(tilt))+100*math.sin(tilt)
    # A descending direction has dot product at least projection/radius
    # with the point's radial unit vector. Bound the residual after scaling.
    scale = 1-maximum/radius
    pad = maximum*math.sqrt(2-2*projection/radius)+(maximum-minimum)+maximum*(1-projection/radius)
    return inner,scale,pad


def high_vertices(triangles,floor):
    """Extreme coordinates of the mesh clipped to the possible contact heights."""
    points = []
    for tri in triangles[triangles[:,:,1].max(axis=1)>=floor]:
        a = tri[-1]
        for b in tri:
            if (a[1]>=floor)!=(b[1]>=floor):
                points.append(a+(b-a)*(floor-a[1])/(b[1]-a[1]))
            if b[1]>=floor:
                points.append(b)
            a = b
    return np.array(points)[:,[0,2]]


def enclose(triangles,a,b,case,error,*,bands=16):
    tilt = math.radians(2)
    bottom = 880-100*math.cos(tilt)-math.hypot(4000,4000)*math.sin(tilt)
    # Each band uses its upper edge for the allowable corner region and
    # a superset of its mesh points (all geometry above the lower edge).
    edges = np.linspace(bottom,triangles[:,:,1].max(),bands+1)
    total = 0
    for floor,peak in zip(edges,edges[1:]):
        result = band(high_vertices(triangles,floor),peak,a,b,case,error)
        if not result["resolved"]:
            return dict(**result,peak_um=peak)
        total += result["cells"]
    return dict(resolved=True,cells=total)


def band(high,peak,a,b,case,error):
    inner,scale,pad = corner_envelope(peak)
    # For a fixed sum of absolute coordinates, radius is largest with
    # one coordinate at 4000. Thus the sum must reach 4000 + inner.
    distance = np.linalg.norm(b-a)/1000
    speed = case["speed_deg_s"]
    lead = case["witness_lead_ms"]/1000
    def pose(t):
        return (a+(b-a)*position(t,distance,50,500)/distance,45+position(t+lead,33.75,speed,360))
    stop = max(rest_time(distance,50,500),rest_time(33.75,speed,360)-lead)
    # Times are relative to translation start, including roll-only motion.
    stack = [(-lead,stop,-error,error)]
    resolved = 0
    corners = np.array([[i*x,j*z] for i in (-1,1) for j in (-1,1)
                         for x,z in ((inner,4000),(4000,inner),(4000,4000))])*scale
    while stack:
        t,u,y,z = stack.pop()
        p,first = pose(t)
        q,last = pose(u)
        angle = math.radians((first+last+y+z)/2)
        c,s = math.cos(angle),math.sin(angle)
        offsets = (corners@np.array([[c,s],[-s,c]])).reshape(4,3,2)
        spread = 200+pad+2*math.hypot(4000,4000)*math.sin(math.radians(last-first+z-y)/4)
        axes = np.array([[1,0],[0,1],[c,s],[-s,c],[c-s,s+c],[c+s,s-c]])
        mesh = high@axes.T
        extents = offsets@axes.T
        start,end = p@axes.T,q@axes.T
        padding = spread*np.abs(axes).sum(axis=1)
        lo = np.minimum(start,end)+extents.min(axis=1)-padding
        hi = np.maximum(start,end)+extents.max(axis=1)+padding
        if not np.any(((lo<=mesh.max(axis=0))&(hi>=mesh.min(axis=0))).all(axis=1)):
            resolved += 1
            continue
        if u-t<1e-6 and z-y<.0001:
            return dict(resolved=False,box=[t,u,y,z])
        if (u-t)*50000>100*(z-y):
            mid = (t+u)/2
            stack.extend([(t,mid,y,z),(mid,u,y,z)])
        else:
            mid = (y+z)/2
            stack.extend([(t,u,y,mid),(t,u,mid,z)])
    return dict(resolved=True,cells=resolved)


def study(root,data):
    keys = ("launch-tracking","launch-witness","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    tracking,witness,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(tracking["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed launch controls")
    path = root/"decoded.glb"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=control["sha256"][path.name]:
        raise ValueError("Changed mesh")
    scene = trimesh.load_scene(path,process=False).dump()
    triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    uv = triangles[:,:,[0,2]]
    near = triangles[((uv.min(axis=1)<=b+6000)&(uv.max(axis=1)>=a-6000)).all(axis=1)]
    return dict(inputs=hashes,envelope=corner_envelope(near[:,:,1].max()),
                cases=[dict(speed_deg_s=c["speed_deg_s"],budget_deg=e,**enclose(near,a,b,c,e))
                       for c in witness["cases"] for e in (4.5,4.9,5)])


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
