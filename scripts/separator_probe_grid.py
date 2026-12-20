"""Quantize a fixed inspection layout under equal shared and independent error bounds."""
import json
from math import floor
from fractions import Fraction

from scripts.separator_probe_shift import PILOT, frozen, layout, control, intervals


def solve(length,width,step):
    # ±0.5 mm common and ±0.5 mm independent produce 1 mm worst gap growth everywhere.
    if any(type(v) is not int or v<=0 for v in (length,width,step)) or length%step or width>length or step<2:
        raise ValueError("Expected aligned integer span, width and step of at least 2 mm")
    units = length//step
    cap = (width-2)//step
    if cap<1:
        raise ValueError("Grid too coarse for strict coverage")
    def positions(n):
        return [step*round(Fraction(i*units,n+1)) for i in range(1,n+1)]
    def assess(xs):
        edges = [0,*xs,length]
        gaps = [b-a for a,b in zip(edges,edges[1:])]
        if min(gaps)<=1:
            raise ValueError("Invalid rounded layout")
        return dict(planes=len(xs),relative_mm=xs,worst_gap_mm=max(gaps)+1,
                    guaranteed=max(gaps)+1<width)
    nominal = layout(length,width,.5,.5)["planes"]
    n = (units-1)//cap
    return dict(step_mm=step,maximum_gap_units=cap,rounded=assess(positions(nominal)),
                planned=assess(positions(n)),one_fewer=assess(positions(n-1)))


def study():
    pilot=frozen("intervals-control",PILOT)
    left,right=pilot["interior_bounds_mm"]
    width=floor(min(b-a for a,b in pilot["interior_union_mm"]))
    rows=[solve(int(right-left),width,s) for s in (2,5,10)]
    coarse=rows[-1]
    xs=coarse["rounded"]["relative_mm"]
    a,b=next((a,b) for a,b in zip(xs,xs[1:]) if b-a==50)
    center=left+(a+b)/2
    case=intervals(control(center/1000))
    (lo,hi),=case["interior_union_mm"]
    if hi-lo<width:
        raise ValueError("Unexpected obstruction width")
    for key in ("rounded","planned"):
        x=[left+v for v in coarse[key]["relative_mm"]]
        shifted=[v+(-.5 if v<center else .5) for v in x]
        coarse[key]["shifted_hits"]=sum(lo<v<hi for v in shifted)
    return dict(schema="daedalus.separator_probe_grid.v1",pilot_sha256=PILOT,
                interior_bounds_mm=[left,right],minimum_width_mm=width,shared_mm=.5,independent_mm=.5,
                plans=rows,challenge=dict(step_mm=10,center_mm=center,blocked_mm=[lo,hi],
                    candidate_sha256=case["candidate_sha256"],opening_mm=case["opening_mm"]),
                scope="Synthetic grid tied to the inspection span. Equal shared and independent bounds only. "
                      "The challenge uses zero shared shift and opposing half-millimetre offsets.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
