"""Continuous underside interference on the seventh return leg of job 400."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import center, swept_peak


def contact_intervals(triangles,start,end,*,half=4.,height=.25):
    """Union of normalized travel intervals with surface at or above the underside."""
    intervals = []
    for tri in triangles[triangles[:,:,1].max(axis=1)>=height]:
        points = []
        a = tri[-1]
        for b in tri:
            if (a[1]>=height)!=(b[1]>=height):
                points.append(a+(b-a)*((height-a[1])/(b[1]-a[1])))
            if b[1]>=height:
                points.append(b)
            a = b
        poly = np.array(points)[:,[0,2]]
        # Separating axes of the clipped polygon and the translating square.
        edges = poly-np.roll(poly,1,axis=0)
        axes = np.vstack((np.eye(2),edges[:,::-1]*[-1,1]))
        lo,hi = 0.,1.
        for axis in axes:
            p = (poly-start)@axis
            radius = half*np.abs(axis).sum()
            speed = (end-start)@axis
            left,right = p.min()-radius,p.max()+radius
            if speed==0:
                if left>0 or right<0:
                    hi = -1.
                    break
            else:
                first,last = sorted((left/speed,right/speed))
                lo,hi = max(lo,first),min(hi,last)
            if lo>hi:
                break
        if lo<=hi:
            intervals.append((lo,hi))
    merged = []
    for lo,hi in sorted(intervals):
        if merged and lo<=merged[-1][1]+1e-12:
            merged[-1][1] = max(hi,merged[-1][1])
        else:
            merged.append([lo,hi])
    return merged


def study(root,data):
    prior = json.loads((data/"workcell-web-400-dropout-clearance.json").read_text())
    raw = (data/"workcell-web-400-dropout-travel.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=prior["route_sha256"]:
        raise ValueError("Route archive changed")
    plans = [c for c in json.loads(raw)["cases"] if c["plan"]=="reallocated"]
    if len(plans)!=2 or any(len(c["stops"])!=7 for c in plans):
        raise ValueError("Expected both seven-stop schedules")
    start, = {center(c["stops"][-1]["angle_deg"],c["stops"][-1]["offset_um"]) for c in plans}
    start,end = np.array(start),np.array(center(0,0))
    length = np.linalg.norm(end-start)
    results = {}
    for filename,digest in prior["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh archive changed")
        scene = trimesh.load_scene(path,process=False).dump()
        # Tray 2, bushing 8, in world millimetres.
        triangles = np.concatenate([m.triangles for m in scene])*1000-[670,787,-690]
        xz = triangles[:,:,[0,2]]
        keep = ((xz.min(axis=1)<=np.maximum(start,end)+4)&
                (xz.max(axis=1)>=np.minimum(start,end)-4)).all(axis=1)
        local = triangles[keep]
        intervals = contact_intervals(local,start,end)
        fraction = sum(b-a for a,b in intervals)
        results[filename] = dict(intervals_mm=(np.array(intervals)*length).tolist(),
                                 contact_mm=fraction*length,percent=100*fraction,
                                 min_gap_um=round(250-1000*swept_peak(local,start,end),6))
    return dict(target="bushing-2-8",sha256=prior["sha256"],route_sha256=prior["route_sha256"],
                start_xz_mm=start.tolist(),end_xz_mm=end.tolist(),length_mm=length,results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
