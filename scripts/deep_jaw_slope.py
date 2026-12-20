"""Exact lateral slope threshold for two wall-mounted rectangular obstructions."""
from fractions import Fraction as Q
import json

from scripts.deep_jaw_route import compare

PARENT = "2415fc347681140ea34cc95a26d70c2e815feac13d166e95f1e7c7f6cdd6185c"


def verify(path, boxes, width, probe, length, limit):
    """Check the whole piecewise linear path in (axial center, left edge) coordinates."""
    if path[0][0] != -.003 or path[-1][0] != .003:
        return False
    for (z,x),(v,y) in zip(path,path[1:]):
        if not (v > z and 0 < min(x,y) and max(x,y)+probe < width):
            return False
        if abs(y-x) > limit*(v-z):
            return False
        for a,b,c,d in boxes:
            lo,hi = max(z,c-length/2),min(v,d+length/2)
            if lo <= hi:
                xs = [x+(y-x)*(p-z)/(v-z) for p in (lo,hi)]
                if max(xs)+probe >= a and min(xs) <= b:
                    return False
    return True


def screen(width, boxes, probe, length):
    if not 0 < probe < width or not 0 < length < .006 or len(boxes) != 2:
        raise ValueError("Expected two gates and a positive probe smaller than the field")
    first,second = sorted(boxes,key=lambda b:b[2])
    if not (first[0] == 0 and 0 < first[1] < width-probe and probe < second[0] < width
            and second[1] == width and -.003 < first[2]-length/2 and second[3]+length/2 < .003
            and first[2] < first[3] < second[2] < second[3]):
        raise ValueError("Expected a left gate followed by a right gate with clear endpoints")
    start = Q(first[3])+Q(length)/2
    finish = Q(second[2])-Q(length)/2
    shift = Q(first[1])+Q(probe)-Q(second[0])
    if shift <= 0:
        raise ValueError("This study requires overlapping lateral exclusion intervals")
    if finish <= start:
        return dict(status="blocked",threshold_um_per_mm=None,trials=[])
    threshold = shift/(finish-start)
    trials = []
    for ratio in (Q(99,100),Q(1),Q(101,100)):
        limit = threshold*ratio
        path = None
        if limit > threshold:
            pad = min((limit-threshold)*(finish-start)/4,
                      (Q(width)-Q(probe)-Q(first[1]))/2,(Q(second[0])-Q(probe))/2)
            right = float(Q(first[1])+pad)
            left = float(Q(second[0])-Q(probe)-pad)
            path = [[-.003,right],[float(start),right],[float(finish),left],[.003,left]]
            if not verify(path,boxes,width,probe,length,float(limit)):
                raise ValueError("Rounded path does not preserve positive clearance")
        trials.append(dict(ratio=float(ratio),limit_um_per_mm=float(limit*1000),path_zx_m=path))
    return dict(status="strict_lower_bound",threshold_um_per_mm=float(threshold*1000),
                free_advance_mm=float((finish-start)*1000),shift_infimum_um=float(shift*10**6),trials=trials)


def study():
    prior = json.loads(compare.model.checked(compare.ROOT/"workcell-deep-jaw-route-v1.json",PARENT))
    rows = []
    for row in prior["results"]:
        if row["variant"] != "opposing":
            continue
        boxes = row["patch_bounds_xmin_xmax_zmin_zmax_m"]
        width = boxes[1][1]
        probe = row["probe_width_um"]*1e-6
        for case in row["results"]:
            result = screen(width,boxes,probe,case["length_mm"]/1000)
            if (result["status"] != "blocked") != case["movable"]:
                raise ValueError("Unlimited lateral motion disagrees with archived route")
            rows.append(dict(mesh_sha256=row["sha256"],width_um=row["width_um"],
                             length_mm=case["length_mm"],**result))
    return dict(schema="daedalus.deep_jaw_slope.v1",parent_sha256=PARENT,results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
