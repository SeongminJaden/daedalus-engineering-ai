"""Robust two-blade placement over the WEB 400 axial uncertainty band."""
from hashlib import sha256
from itertools import product
import json
from math import isclose, isfinite

from scripts.workcell_jacket_placement_band import DATA, ROOT, placement

WIDTH_SHA = "bb4cdbb5cd955dc885bea74a909ea5258f258a02ceea193a23e00d4908ec988f"
WIDTH = 2.54
COMMON = .010


def evaluate(bounds, center_error, width_error, *, command=None):
    """Return signed side clearance for a single command chosen before fabrication."""
    if not (isfinite(center_error) and center_error >= 0 and 0 <= width_error < WIDTH):
        raise ValueError("Invalid fabrication bounds")
    if len(bounds) != 2 or any(not (isfinite(a) and isfinite(b) and a < b) for a,b in bounds):
        raise ValueError("Expected two open gaps")
    lower = max(a for a,b in bounds)
    upper = min(b for a,b in bounds)
    shift = (lower+upper)/2 if command is None else command
    margin = min(shift-lower,upper-shift)-(WIDTH+width_error)/2-COMMON-center_error
    clearances = []
    for motion,p,q,w,v in product((-1,1),repeat=5):
        for (a,b),offset,delta in zip(bounds,(p,q),(w,v),strict=True):
            center = shift+motion*COMMON+offset*center_error
            radius = (WIDTH+delta*width_error)/2
            clearances.append(min(center-radius-a,b-center-radius))
    if not isclose(margin,min(clearances),abs_tol=1e-12):
        raise ValueError("Corner screen disagrees with interval clearance")
    return dict(center_error_mm=center_error,full_width_error_mm=width_error,
                shift_mm=shift,side_margin_mm=margin,corner_min_mm=min(clearances))


def study():
    raw = (DATA/"workcell-jacket-width-v1.json").read_bytes()
    if sha256(raw).hexdigest() != WIDTH_SHA:
        raise ValueError("Changed width baseline")
    baseline = json.loads(raw)
    archive = json.loads((DATA/"workcell-jacket-span-v1.json").read_bytes())
    span = [505.26,510.76]
    result = dict(schema="daedalus.jacket_tolerance.v1",job=400,width_sha256=WIDTH_SHA,
                  width_mm=WIDTH,common_error_mm=COMMON,span_mm=span,
                  scope="One command per mesh over 508.01 +/- 1 mm, 3.5 mm long blades. "
                        "32 signed combinations of motion, independent placement and full-width errors.")
    for key,path in (("source",DATA/"complex-workcell-001.glb"),
                     ("export",ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb")):
        control = archive[key]
        gaps = placement(path,control)(*span)["independent"]
        if [g["first_cable"] for g in gaps] != [1,4]:
            raise ValueError("Changed blade pair")
        bounds = [[g["shift_mm"]+s*g["max_width_mm"]/2 for s in (-1,1)] for g in gaps]
        rows = [evaluate(bounds,p,w) for p,w in [(0,0),(.002,.004),(.002,.006)]]
        limit = baseline[key][0]["limiting_width_mm"]
        if not isclose(WIDTH+2*rows[0]["side_margin_mm"],limit,abs_tol=1e-10,rel_tol=0):
            raise ValueError("Single command baseline changed")
        result[key] = dict(sha256=control["sha256"],bounds_mm=bounds,rows=rows)
    for src,dst in (("source","export"),("export","source")):
        shift = result[src]["rows"][0]["shift_mm"]
        result[f"{src}_to_{dst}"] = evaluate(result[dst]["bounds_mm"],.002,.004,command=shift)
    return result


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
