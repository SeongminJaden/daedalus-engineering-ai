"""Size a location-independent inspection grid from a minimum open obstruction width."""
from fractions import Fraction
from hashlib import sha256
import json
import math

from scripts.separator_intervals import DATA, control, study as intervals

PILOT = "9c123257e6d82eeff26b2f57cb6517fb4767ef3a3b779cd4177a556f3269dec1"
WEB = "36a4967badd45c8406e13c317612fa4db24c567a130bb0c2f083852dcc9fbd4f"


def count(length,width):
    if not 0<width<=length or not math.isfinite(length):
        raise ValueError("Expected a positive width within the inspection span")
    # n interior probes leave n+1 gaps. Equality can miss an open interval.
    return Fraction(length)//Fraction(width)


def frozen(name,digest):
    blob = (DATA/f"separator-{name}-v1.json").read_bytes()
    if sha256(blob).hexdigest()!=digest:
        raise ValueError("Changed planning reference")
    return json.loads(blob)


def study():
    pilot = frozen("intervals-control",PILOT)
    web = frozen("phase-web-400",WEB)
    left,right = pilot["interior_bounds_mm"]
    if web["interior_bounds_mm"]!=[left,right]:
        raise ValueError("Mismatched inspection bounds")
    length = right-left
    width = math.floor(min(b-a for a,b in pilot["interior_union_mm"]))
    n = count(length,width)
    plans = {str(k):[left+i*length/(k+1) for i in range(1,k+1)] for k in (n-1,n)}
    def evaluate(x):
        r = intervals(control(x/1000))
        (a,b), = r["interior_union_mm"]
        return dict(center_mm=x,sha256=r["candidate_sha256"],blocked_mm=[a,b],
                         meets_width_assumption=b-a>=width,
                         hits={k:sum(a<p<b for p in xs) for k,xs in plans.items()})
    rows = [evaluate(x) for x in range(75,1076,10)]
    challenges = [evaluate(left+length*(i+.5)/n) for i in (n//2-1,n//2)]
    budgets = []
    for case in web["cases"]:
        narrowest = min((b-a for a,b in case["spans_mm"]),default=None)
        budgets.append(dict(opening_mm=case["opening_mm"],minimum_union_width_mm=narrowest,
                            planes=count(length,narrowest) if narrowest is not None else None))
    return dict(schema="daedalus.separator_probe_budget.v1",pilot_sha256=PILOT,web_phase_sha256=WEB,
                interior_bounds_mm=[left,right],opening_mm=pilot["opening_mm"],minimum_width_mm=width,
                required_planes=n,positions_mm=plans,rows=rows,
                central_gap_challenges=challenges,
                misses={k:sum(r["hits"][k]==0 for r in rows) for k in plans},
                web_retrospective=budgets,scope="Exact placement in X. Guarantee assumes a contiguous open "
                "obstruction at least as wide as the chosen minimum. WEB widths size hypothetical grids only.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
