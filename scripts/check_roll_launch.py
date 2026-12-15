"""Bound translation/roll launch offsets on leg four of the reversed job 400 tour."""
import hashlib
import heapq
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_travel import center,rest_time
from scripts.check_return_contact import reach_time
from scripts.check_scheduled_yaw import slab_margin


def time_span(i,divisions,distance,speed,acceleration):
    """Time at a normalized position cell, including waits before and after motion."""
    def edge(j):
        return reach_time(distance*(j/divisions),distance,speed,acceleration)
    return (-np.inf if i==0 else edge(i),np.inf if i+1==divisions else edge(i+1))


def refine_lead(near,a,b,linear,angular,unresolved,divisions,*,split_yaw=False,yaw_error=5):
    """Split the earliest unresolved cells until the first one reaches 512 divisions."""
    if not 0<=yaw_error<=5:
        raise ValueError("Refinement must stay within the archived five-degree envelope")
    def unresolved_yaw(p,q,low,high):
        if slab_margin(near,p,q,low,high,200,corner=13)>=0:
            return False
        if high-low<=.125:
            return True
        mid = (low+high)/2
        return unresolved_yaw(p,q,mid,high) or unresolved_yaw(p,q,low,mid)
    queue = []
    def push(i,j,n):
        _,end = time_span(i,n,*linear)
        start,_ = time_span(j,n,*angular)
        heapq.heappush(queue,(start-end,i,j,n))
    for i,j in unresolved:
        push(i,j,divisions)
    while queue:
        lead,i,j,n = heapq.heappop(queue)
        if n>=512:
            return dict(lead_ms=lead*1000,cell=[i,j],divisions=n)
        n *= 2
        for x in (2*i,2*i+1):
            p,q = [np.array([u,880,v]) for u,v in (a+(b-a)*x/n,a+(b-a)*(x+1)/n)]
            for y in (2*j,2*j+1):
                low,high = 45+33.75*y/n,45+33.75*(y+1)/n
                if slab_margin(near,p,q,low,high,200,yaw_error=yaw_error)<0:
                    if split_yaw and not unresolved_yaw(p,q,low-yaw_error,high+yaw_error):
                        continue
                    push(x,y,n)
    raise ValueError("Corner witness unexpectedly excluded")


def study(root,data,divisions=32):
    keys = ("reverse-order","alternate-order","schedule-travel","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    reverse,forward,travel,control = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(reverse["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed controls")
    order = reverse["cases"][0]["order"]
    stops = [travel["stops"][i] for i in order[2:4]]
    if stops!=[[270,250],[303.75,1000]]:
        raise ValueError("Unexpected reversed segment")
    a,b = np.array([center(*s) for s in stops])*1000
    path = root/"decoded.glb"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=control["sha256"][path.name]:
        raise ValueError("Changed mesh")
    scene = trimesh.load_scene(path,process=False).dump()
    triangles = np.concatenate([m.triangles for m in scene])*1e6-[870000,787000,-620000]
    uv = triangles[:,:,[0,2]]
    near = triangles[((uv.min(axis=1)<=np.maximum(a,b)+6000)&(uv.max(axis=1)>=np.minimum(a,b)-6000)).all(axis=1)]
    points = np.linspace([a[0],880,a[1]],[b[0],880,b[1]],divisions+1)
    yaws = np.linspace(45,78.75,divisions+1)
    margins = np.array([[slab_margin(near,p,q,y,z,200,yaw_error=5) for y,z in zip(yaws,yaws[1:])]
                        for p,q in zip(points,points[1:])])
    unresolved = np.argwhere(margins<0).tolist()
    distance = np.linalg.norm(b-a)/1000
    cases = []
    for case,old in zip(reverse["cases"],forward["cases"],strict=True):
        linear = distance,case["speed_mm_s"],case["acceleration_mm_s2"]
        angular = 33.75,case["roll_speed_deg_s"],360
        # Positive lead means roll starts before translation.
        windows = []
        for i,j in unresolved:
            x0,x1 = time_span(i,divisions,*linear)
            y0,y1 = time_span(j,divisions,*angular)
            windows.append((y0-x1,y1-x0))
        lead = rest_time(*angular)-old["witness"]["time_s"]-case["paired"]["time_s"]
        if not any(lo<=lead<=hi for lo,hi in windows):
            raise ValueError("Missing known near-corner pose")
        refined = refine_lead(near,a,b,linear,angular,unresolved,divisions)
        cases.append(dict(refined=refined,roll_deg_s=angular[1],move_ms=rest_time(*linear)*1000,roll_ms=rest_time(*angular)*1000,
                          first_unresolved_lead_ms=min(lo for lo,hi in windows)*1000,
                          witness_lead_ms=lead*1000,normal_gap_um=old["witness"]["normal_gap_um"]))
    return dict(inputs=hashes,divisions=divisions,unresolved=unresolved,
                minimum_resolved_um=float(margins[margins>=0].min()),cases=cases)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
