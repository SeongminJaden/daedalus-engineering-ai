"""Separate shared and independent axial placement errors on the 46 mm control."""
from fractions import Fraction
import json
import math

from scripts.separator_probe_budget import PILOT, frozen, control, intervals


def layout(length,width,shared,independent):
    if not all(math.isfinite(x) for x in (length,width,shared,independent)) or not (
            0<width<=length and shared>=0 and independent>=0 and 2*independent<width):
        raise ValueError("Invalid span, width or uncertainty")
    length,width,c,e = map(Fraction,(length,width,shared,independent))
    n = (length+2*c-2*e)//(width-2*e)
    pitch = (length+2*c-2*e)/(n+1)
    first = pitch+e-c
    if pitch<=2*e or first<=c+e:
        raise ValueError("Model requires ordered interior probes throughout the error range")
    return dict(shared_mm=shared,independent_mm=independent,planes=n,first_mm=float(first),
                pitch_mm=float(pitch),worst_gap_mm=float(pitch+2*e),
                one_fewer_gap_bound_mm=float((length+2*c-2*e)/n+2*e))


def study():
    pilot = frozen("intervals-control",PILOT)
    left,right = pilot["interior_bounds_mm"]
    length = right-left
    width = math.floor(min(b-a for a,b in pilot["interior_union_mm"]))
    plans = [layout(length,width,c,e) for c,e in ((0,0),(1,0),(.5,.5),(0,1))]
    rows = []
    for x in (32.8,575.):
        case = intervals(control(x/1000))
        (a,b), = case["interior_union_mm"]
        if b-a<width:
            raise ValueError("Challenge violates minimum width")
        checks = []
        for p in plans:
            nominal = [left+p["first_mm"]+i*p["pitch_mm"] for i in range(p["planes"])]
            checks.append(dict(planes=p["planes"],nominal_hits=sum(a<v<b for v in nominal),
                               shared_plus_one_hits=sum(a<v+1<b for v in nominal),
                               opposing_one_hits=sum(a<(v-1 if v<x else v+1)<b for v in nominal)))
        rows.append(dict(center_mm=x,blocked_mm=[a,b],candidate_sha256=case["candidate_sha256"],checks=checks))
    return dict(schema="daedalus.separator_probe_shift.v1",pilot_sha256=PILOT,
                interior_bounds_mm=[left,right],minimum_width_mm=width,opening_mm=pilot["opening_mm"],
                plans=plans,challenges=rows,scope="Synthetic sensitivity comparison. Both 1 mm stress tests "
                "apply to every layout and can exceed its design assumptions. No measured positioning data.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
