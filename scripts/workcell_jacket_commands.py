"""Minimum lateral command count for equal axial measurement bins on WEB 400."""
from hashlib import sha256
import json

from scripts.workcell_jacket_placement_band import ROOT, DATA, WIDTH, placement

SOURCE = "d70503d8efbf51beb359efaa817b072f2014c6128af7b8853bda8020d9b908c7"
LENGTH = 3.5
N = 128


def cover(intervals):
    """Each greedy trigger is disjoint from the previous ones, giving a lower bound."""
    empty = [i for i,(lo,hi) in enumerate(intervals) if lo>hi]
    if empty:
        return dict(infeasible=empty,commands=None)
    groups = []
    for i in sorted(range(len(intervals)),key=lambda i:intervals[i][1]):
        lo,hi = intervals[i]
        if not groups or lo>groups[-1]["right"]:
            groups.append(dict(right=hi,bins=[]))
        groups[-1]["bins"].append(i)
    commands = []
    for group in groups:
        ids = group["bins"]
        left = max(intervals[i][0] for i in ids)
        commands.append(dict(bins=ids,witness=ids[0],shift_mm=(left+group["right"])/2))
    return dict(infeasible=[],commands=commands)


def interval(report):
    d = (report["translated_max_width_mm"]-WIDTH)/2
    return report["best_shift_mm"]-d,report["best_shift_mm"]+d


def inspect(path,prior,center):
    measure = placement(path,prior)
    fine = []
    points = []
    for i in range(N+1):
        x = center-1+2*i/N
        a,b = x-LENGTH/2,x+LENGTH/2
        points.append(interval(measure(a,b)))
        if i<N:
            fine.append(interval(measure(a,b+2/N)))
    rows = []
    for count in (1,2,4,8,16,32,64,128):
        step = N//count
        bins = [(max(x for x,y in fine[i:i+step]),min(y for x,y in fine[i:i+step]))
                for i in range(0,N,step)]
        rows.append(dict(bin_count=count,bin_width_mm=2/count,**cover(bins)))
    return dict(sha256=prior["sha256"],fine_intervals_mm=fine,point_intervals_mm=points,
                sampled_lower_bound=len(cover(points)["commands"]),cases=rows)


def study():
    raw = (DATA/"workcell-jacket-alignment-error-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Placement archive changed")
    old = json.loads(raw)
    result = dict(schema="daedalus.jacket_commands.v1",job=400,source_sha256=SOURCE,
                  center_mm=old["center_mm"],length_mm=LENGTH,width_mm=WIDTH,
                  scope="Axial error from -1 to +1 mm, bins in ascending order. One lateral shift per "
                        "bin, reusable across bins. Tangency allowed. Exact bin identification assumed.")
    for key,path in (("source",DATA/"complex-workcell-001.glb"),
                     ("export",ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb")):
        result[key] = inspect(path,old[key],old["center_mm"])
    return result


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
