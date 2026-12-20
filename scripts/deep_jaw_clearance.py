"""Minimum planar separation and registration budgets for fixed probe paths."""
from fractions import Fraction as Q
import json
from math import sqrt

from scripts.deep_jaw_slope import compare, verify

PARENT = "630eefe190fb29843b853da614375270a7e37075b3bd689b17461a3efff3707f"


def segment(start, finish, bounds):
    """Minimize squared distance to a closed rectangle, exactly for rational inputs."""
    velocity = [b-a for a,b in zip(start,finish,strict=True)]
    cuts = {Q(0),Q(1)}
    for x,v,limits in zip(start,velocity,bounds,strict=True):
        if v:
            cuts.update((edge-x)/v for edge in limits if 0 < (edge-x)/v < 1)
    levels = sorted(cuts)
    for a,b in zip(levels,levels[1:]):
        linear = quadratic = Q(0)
        for x,v,(lo,hi) in zip(start,velocity,bounds,strict=True):
            mid = x+v*(a+b)/2
            if mid < lo or mid > hi:
                linear += v*(x-(lo if mid < lo else hi))
                quadratic += v*v
        if quadratic and a < -linear/quadratic < b:
            cuts.add(-linear/quadratic)
    def evaluate(t):
        point = [x+t*v for x,v in zip(start,velocity)]
        shift = [min(hi,max(lo,x))-x for x,(lo,hi) in zip(point,bounds)]
        return sum(d*d for d in shift),t,shift
    return min(map(evaluate,cuts))


def budget(path, boxes, width, probe, length):
    width,probe,length = map(Q,(width,probe,length))
    path = [list(map(Q,p)) for p in path]
    candidates = []
    for i,(start,end) in enumerate(zip(path,path[1:])):
        z,v = start[0],end[0]
        if z >= v:
            raise ValueError("Path must advance in Z")
        for j,(a,b,c,d) in enumerate(boxes):
            bounds = ((Q(c)-length/2,Q(d)+length/2),(Q(a)-probe,Q(b)))
            dist,t,shift = segment(start,end,bounds)
            candidates.append((dist,i,f"patch-{j}",t,shift))
        for t,x in ((0,start[1]),(1,end[1])):
            for name,dx in (("left",-x),("right",width-probe-x)):
                if not 0 < x < width-probe:
                    raise ValueError("Probe touches or crosses a wall")
                candidates.append((dx*dx,i,name,Q(t),[Q(0),dx]))
    dist,i,name,t,shift = min(candidates)
    if dist <= 0:
        raise ValueError("Probe touches an obstacle")
    trials = []
    for ratio in (Q(99,100),Q(1),Q(101,100)):
        radius2 = dist*ratio**2
        trials.append(dict(ratio=float(ratio),positive_clearance=radius2<dist,
                           contact_possible=radius2>=dist))
    return dict(minimum_gap_nm=sqrt(float(dist))*1e9,segment=i,fraction=float(t),obstacle=name,
                contact_offset_zx_nm=[float(d*10**9) for d in shift],trials=trials)


def study():
    source = json.loads(compare.model.checked(compare.ROOT/"workcell-deep-jaw-slope-v1.json",PARENT))
    routes = json.loads(compare.model.checked(compare.ROOT/"workcell-deep-jaw-route-v1.json",source["parent_sha256"]))
    rows = []
    for case in source["results"]:
        if case["status"] == "blocked":
            continue
        original, = [r for r in routes["results"] if r["sha256"] == case["mesh_sha256"]]
        boxes = original["patch_bounds_xmin_xmax_zmin_zmax_m"]
        width = boxes[1][1]
        probe = original["probe_width_um"]*1e-6
        length = case["length_mm"]/1000
        trial, = [r for r in case["trials"] if r["path_zx_m"]]
        args = trial["path_zx_m"],boxes,width,probe,length
        if not verify(*args,trial["limit_um_per_mm"]*.001):
            raise ValueError("Archived witness changed")
        rows.append(dict(width_um=case["width_um"],mesh_sha256=case["mesh_sha256"],**budget(*args)))
    return dict(schema="daedalus.deep_jaw_clearance.v1",parent_sha256=PARENT,results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
