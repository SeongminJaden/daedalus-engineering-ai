"""Recover strand associations from ordered scans with an unknown common translation."""
from hashlib import sha256
from itertools import combinations, product
import json

from scripts.workcell_jacket_tracking import DELETION, ROOT, links, observations

SOURCE = "79493381aee39ff067cf661bab586fe6ce9652ca7f365bc0f0f0ce978e552ce8"
SLOTS = tuple(combinations(range(5),4))
TEMPLATES = tuple((a+b,links(a+b)) for a,b in product(SLOTS,repeat=2))
MAPS = set(m for _,m in TEMPLATES)


def feasible(z,radius):
    """Compare a pairwise distance bound with a nominal 9 mm comb fit."""
    if len(z)!=8 or not 0<=radius<4.49 or any(z[i]>=z[i+1] for i in (0,1,2,4,5,6)):
        raise ValueError("Expected two ordered four-point scans below half pitch")
    gate = 2*radius+1e-10
    edges = {(i,j) for i,x in enumerate(z[:4]) for j,y in enumerate(z[4:]) if abs(x-y)<=gate}
    ordered = {m for m in MAPS if m<=edges}
    fitted = set()
    for slots,m in TEMPLATES:
        if m in ordered:
            offsets = [x-9*k for x,k in zip(z,slots)]
            # Allow 1 micrometre per center for nominal pitch approximation.
            if max(offsets)-min(offsets)<=gate+0.002:
                fitted.add(m)
    return ordered,fitted


def assess(rows,radius):
    counts = [dict(correct=0,wrong=0,ambiguous=0,inconsistent=0) for _ in range(2)]
    for x in rows:
        truth = links(x)
        for errors in product((-radius,radius),repeat=8):
            z = tuple(float(v)+e for v,e in zip(x,errors))
            for c,maps in zip(counts,feasible(z,radius)):
                if not maps:
                    c["inconsistent"] += 1
                elif len(maps)>1:
                    c["ambiguous"] += 1
                else:
                    c["correct" if truth in maps else "wrong"] += 1
    return dict(radius_mm=radius,ordered=counts[0],pitch=counts[1])


def study():
    def load(name,digest):
        raw = (ROOT/f"workcell-jacket-{name}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Scan source changed")
        return json.loads(raw)
    prior = load("tracking",SOURCE)
    centers = load("deletion",DELETION)["centers_mm"]
    cases = []
    for case in prior["cases"]:
        repeat = case["repeat"]
        rows = [x for _,_,x,_ in observations("A"*len(centers),centers,repeat)]
        if len(rows)!=case["views"]:
            raise ValueError("Scan count changed")
        cases.append(dict(repeat=repeat,views=len(rows),tests=[assess(rows,r) for r in (2.24,2.26)]))
    return dict(schema="daedalus.jacket_alignment.v1",source_sha256=[SOURCE,DELETION],cases=cases,
                scope="Aligned synthetic endpoint scans. Accept only a unique association map. "
                      "The pitch fit assumes nominal centers within 0.001 mm and one common translation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
