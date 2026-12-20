"""Use two independent fixture landmarks to estimate relative scan translation."""
from hashlib import sha256
from itertools import product
from math import isfinite
import json

from scripts.workcell_jacket_registration import ROOT, DELETION, observations, links, bounds

SOURCE = "016b0f785e14fac40e3df67e4dad4c3737531694439fb08132e15a03a6cb4a0f"
SHIFT = 0.10
ERROR = 0.03


def estimate(a,b,error):
    if error<0 or len(a)!=2 or len(b)!=2 or not all(map(isfinite,(*a,*b,error))):
        raise ValueError("Expected two corresponding landmarks and a nonnegative error bound")
    shifts = [y-x for x,y in zip(a,b)]
    lo,hi = max(shifts)-2*error,min(shifts)+2*error
    if lo>hi+1e-10:
        return None
    mid = sum(shifts)/2
    return min(lo,mid),max(hi,mid)


def windows():
    groups = {}
    for u,v,w,x in product((-ERROR,ERROR),repeat=4):
        span = estimate((u,80+v),(SHIFT+w,80+SHIFT+x),ERROR)
        lo,hi = (round(s,10) for s in span)
        mid = (lo+hi)/2
        for method,left,right in (("midpoint",mid,mid),("intersection",lo,hi)):
            key = method,left,right
            groups[key] = groups.get(key,0)+1
    return groups


def assess(rows,radius):
    groups = windows()
    totals = {method:dict(correct=0,wrong=0,ambiguous=0,inconsistent=0)
              for method in ("midpoint","intersection")}
    for x in rows:
        truth = links(x)
        for errors in product((-radius,radius),repeat=8):
            z = tuple(float(v)+e+(SHIFT if i>=4 else 0) for i,(v,e) in enumerate(zip(x,errors)))
            intervals = list(bounds(z,radius))
            for (method,left,right),weight in groups.items():
                maps = {m for m,lo,hi in intervals if lo<=right and hi>=left}
                if not maps:
                    key = "inconsistent"
                elif len(maps)>1:
                    key = "ambiguous"
                else:
                    key = "correct" if truth in maps else "wrong"
                totals[method][key] += weight
    return totals


def study():
    def load(name,digest):
        raw = (ROOT/f"workcell-jacket-{name}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed experiment input")
        return json.loads(raw)
    prior = load("registration",SOURCE)
    centers = load("deletion",DELETION)["centers_mm"]
    cases = []
    for c in prior["cases"]:
        rows = [x for _,_,x,_ in observations("A"*len(centers),centers,c["repeat"])]
        cases.append(dict(repeat=c["repeat"],radius_mm=c["radius_mm"],
                          **assess(rows,c["radius_mm"])))
    return dict(schema="daedalus.jacket_landmarks.v1",source_sha256=[SOURCE,DELETION],cases=cases,
                shift_mm=SHIFT,landmark_error_mm=ERROR,landmark_spacing_mm=80,
                scope="Synthetic translation only. Cross every cable endpoint pattern with 16 landmark "
                      "error patterns. Score the entire association map, including nonmatches.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
