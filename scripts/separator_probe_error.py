"""Plan interior inspection planes under independent bounded positioning errors."""
from fractions import Fraction
import json
import math

from scripts.separator_probe_budget import PILOT, WEB, frozen, control, intervals


def plan(length,width,error):
    if not (0<width<=length and math.isfinite(length) and math.isfinite(error) and error>=0):
        raise ValueError("Invalid span, obstruction width or position error")
    length,width,error = map(Fraction,(length,width,error))
    if width<=2*error:
        return None
    n = (length-2*error)//(width-2*error)
    step = (length-2*error)/(n+1)
    return dict(planes=n,first_mm=float(step+error),pitch_mm=float(step),
                worst_gap_mm=float(step+2*error),
                one_fewer_worst_gap_mm=float((length-2*error)/n+2*error))


def study():
    pilot = frozen("intervals-control",PILOT)
    web = frozen("phase-web-400",WEB)
    left,right = pilot["interior_bounds_mm"]
    length = right-left
    width = math.floor(min(b-a for a,b in pilot["interior_union_mm"]))
    error = 1
    layout = plan(length,width,error)
    center = (left+right)/2
    case = intervals(control(center/1000))
    (a,b), = case["interior_union_mm"]
    challenges = []
    for n in (layout["planes"]-1,layout["planes"]):
        xs = [left+error+i*(length-2*error)/(n+1) for i in range(1,n+1)]
        shifted = [x-error if x<center else x+error for x in xs]
        challenges.append(dict(planes=n,nominal_mm=xs,shifted_mm=shifted,
                               nominal_hits=sum(a<x<b for x in xs),
                               shifted_hits=sum(a<x<b for x in shifted),
                               guaranteed_hits=sum(a<x-error and x+error<b for x in xs)))
    budgets = []
    for c in web["cases"]:
        w = min((hi-lo for lo,hi in c["spans_mm"]),default=None)
        budgets.append(dict(opening_mm=c["opening_mm"],width_mm=w,
                            status="clear" if w is None else "unresolvable" if w<=2*error else "bounded",
                            layout=plan(length,w,error) if w is not None else None))
    return dict(schema="daedalus.separator_probe_error.v1",pilot_sha256=PILOT,web_phase_sha256=WEB,
                interior_bounds_mm=[left,right],minimum_width_mm=width,error_bound_mm=error,
                layout=layout,center_mm=center,candidate_sha256=case["candidate_sha256"],
                opening_mm=case["opening_mm"],blocked_mm=[a,b],challenges=challenges,
                retrospective=budgets,scope="Independent bounded X errors, known minimum open width. "
                "The displacement and position errors are synthetic. No physical inspection data.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
