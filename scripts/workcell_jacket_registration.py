"""Test bounded relative translation between synthetic scans of five cable slots."""
from hashlib import sha256
from itertools import product
import json

from scripts.workcell_jacket_alignment import ROOT, DELETION, SLOTS, TEMPLATES, observations, links

SOURCE = "0005051663c86d9184630deeda8916744df9971580f1ca9ee5fb68a8599f7037"
CANDIDATES = {(slots[:4],slots[4:]):m for slots,m in TEMPLATES}


def spans(scan,gate):
    for slots in SLOTS:
        offsets = [x-9*k for x,k in zip(scan,slots,strict=True)]
        lo,hi = min(offsets),max(offsets)
        if hi-lo<=gate+0.002:
            yield slots,lo,hi


def bounds(z,radius):
    """Return the range of scan B minus scan A translation for each template."""
    if len(z)!=8 or not 0<=radius<4.49 or any(z[i]>=z[i+1] for i in (0,1,2,4,5,6)):
        raise ValueError("Expected two ordered four-point scans below half pitch")
    gate = 2*radius+1e-10
    for (a,amin,amax),(b,bmin,bmax) in product(spans(z[:4],gate),spans(z[4:],gate)):
        m = CANDIDATES[a,b]
        lo = bmax-amin-gate-0.002
        hi = bmin-amax+gate+0.002
        for i,j in m:
            # A shared center has the same pitch error in both scans.
            d = z[4+j]-z[i]
            lo,hi = max(lo,d-gate),min(hi,d+gate)
        if lo<=hi:
            yield m,lo,hi


def score(rows,radius):
    settings = [(0.,0.)]+[(shift,tol) for shift in (-0.1,0.1) for tol in (0.,0.1)]
    totals = {s:dict(correct=0,wrong=0,ambiguous=0,inconsistent=0) for s in settings}
    for x in rows:
        truth = links(x)
        for errors in product((-radius,radius),repeat=8):
            z = tuple(float(v)+e for v,e in zip(x,errors))
            intervals = list(bounds(z,radius))
            for (shift,tol),counts in totals.items():
                # Shifting every B detection translates every feasible interval equally.
                maps = {m for m,lo,hi in intervals if lo+shift<=tol and hi+shift>=-tol}
                if not maps:
                    counts["inconsistent"] += 1
                elif len(maps)>1:
                    counts["ambiguous"] += 1
                else:
                    counts["correct" if truth in maps else "wrong"] += 1
    return [dict(shift_mm=s,tolerance_mm=t,**v) for (s,t),v in totals.items()]


def study():
    def load(name,digest):
        raw = (ROOT/f"workcell-jacket-{name}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Scan source changed")
        return json.loads(raw)
    prior = load("alignment",SOURCE)
    centers = load("deletion",DELETION)["centers_mm"]
    cases = []
    for c in prior["cases"]:
        rows = [x for _,_,x,_ in observations("A"*len(centers),centers,c["repeat"])]
        for baseline in c["tests"]:
            radius = baseline["radius_mm"]
            tests = score(rows,radius)
            if any(tests[0][k]!=v for k,v in baseline["pitch"].items()):
                raise ValueError("Aligned fit changed")
            cases.append(dict(repeat=c["repeat"],radius_mm=radius,tests=tests))
    return dict(schema="daedalus.jacket_registration.v1",source_sha256=[SOURCE,DELETION],cases=cases,
                scope="Synthetic endpoint patterns with a common translation of scan B. "
                      "Accept a unique map across all allowed relative translations.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
