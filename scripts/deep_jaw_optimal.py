"""Maximize planar translation clearance for symmetric opposing half-width patches."""
from fractions import Fraction as Q
import json
from math import hypot, isclose, nextafter, inf

from scripts import deep_jaw_clearance as clearance

PARENT = "985c30a4e608b401c30e91afca57ec553c9856b58ded84d2940f50d4f6020e5a"


def optimize(boxes, probe, length, ratio):
    first,second = boxes
    width = second[1]
    half = width/2
    if not (first[0] == 0 and first[1] == second[0] == half and
            first[2] == -second[3] and first[3] == -second[2] and
            -.003 < first[2]-length/2 < first[3]-length/2 < 0 and
            0 < probe < half and length > 0 and ratio > 0):
        raise ValueError("Requires two symmetric opposed gates and a fitting probe")
    advance = 2*Q(second[2])-Q(length)
    if advance <= 0 or ratio <= 1:
        return dict(ratio=ratio,status="blocked",path_zx_m=None)
    slope = float(Q(str(ratio))*Q(probe)/advance)
    # Plateau centers maximize wall clearance. The diagonal passes through the
    # midpoint of the facing corners, then clips to the two plateaus.
    wall = (half-probe)/2
    turn = nextafter(half/(2*slope),inf)
    if turn >= .003:
        raise ValueError("Ramp exceeds registered field")
    path = [[-.003,half+wall],[-turn,half+wall],[turn,wall],[.003,wall]]
    diagonal = (slope*float(advance)-probe)/(2*hypot(1.,slope))
    upper = min(wall,diagonal)
    if not clearance.verify(path,boxes,width,probe,length,slope):
        raise ValueError("Invalid slope or obstacle contact")
    result = clearance.budget(path,boxes,width,probe,length)
    if not isclose(result["minimum_gap_nm"],upper*1e9,rel_tol=1e-11,abs_tol=1e-11):
        raise ValueError("Path misses the geometric upper bound")
    return dict(ratio=ratio,status="clear",path_zx_m=path,slope_um_per_mm=slope*1000,
                upper_nm=upper*1e9,limiter="wall" if wall<=diagonal else "slope",verified=result)


def study():
    checked = clearance.compare.model.checked
    root = clearance.compare.ROOT
    controls = json.loads(checked(root/"workcell-deep-jaw-clearance-v1.json",PARENT))
    slopes = json.loads(checked(root/"workcell-deep-jaw-slope-v1.json",controls["parent_sha256"]))
    routes = json.loads(checked(root/"workcell-deep-jaw-route-v1.json",slopes["parent_sha256"]))
    rows = []
    for control in controls["results"]:
        mesh = control["mesh_sha256"]
        route, = [r for r in routes["results"] if r["sha256"]==mesh]
        case, = [s for s in slopes["results"] if s["mesh_sha256"]==mesh and s["trials"]]
        boxes = route["patch_bounds_xmin_xmax_zmin_zmax_m"]
        probe = route["probe_width_um"]*1e-6
        tests = [optimize(boxes,probe,case["length_mm"]/1000,r) for r in (1.,1.01,1.1,1.5,2.)]
        rows.append(dict(width_um=route["width_um"],mesh_sha256=mesh,
                         archived_gap_at_101_percent_nm=control["minimum_gap_nm"],cases=tests))
    return dict(schema="daedalus.deep_jaw_optimal.v1",parent_sha256=PARENT,results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
