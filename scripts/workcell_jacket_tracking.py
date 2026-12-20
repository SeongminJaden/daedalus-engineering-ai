"""Mutual nearest-neighbor association on aligned incomplete synthetic cable scans."""
from hashlib import sha256
from itertools import product
import json

from scripts.workcell_jacket_matches import ROOT, DELETION, links, observations

SOURCE = "6247fecea5df7509c1fb6a2056adc0bb97f06673ad10b9399560fb7618954464"


def nearest(x, scan):
    distances = [abs(x-y) for y in scan]
    d = min(distances)
    return distances.index(d) if distances.count(d)==1 else None


def associate(a, b, gate, *, reject_within=None):
    pairs = set()
    for i,x in enumerate(a):
        j = nearest(x,b)
        if j is not None and abs(x-b[j])<=gate+1e-10 and nearest(b[j],a)==i:
            pairs.add((i,j))
    # Each view omits one of five. The same omission twice gives four matches.
    if len(pairs)==3 and reject_within is not None:
        i, = set(range(4))-{u for u,_ in pairs}
        j, = set(range(4))-{v for _,v in pairs}
        if abs(a[i]-b[j])<=reject_within+1e-10:
            return None
    return pairs if len(pairs)>=3 else None


def evaluate(rows, radius, gate, guard):
    totals = dict(correct=0,wrong=0,abstain=0)
    for x in rows:
        expected = links(x)
        for delta in product((-radius,radius),repeat=8):
            z = [float(v)+e for v,e in zip(x,delta,strict=True)]
            result = associate(z[:4],z[4:],gate,reject_within=2*radius if guard else None)
            key = "abstain" if result is None else "correct" if result==expected else "wrong"
            totals[key] += 1
    return dict(radius_mm=radius,gate_mm=gate,guard=guard,**totals)


def study():
    def load(name,digest):
        raw = (ROOT/f"workcell-jacket-{name}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed scan source")
        return json.loads(raw)
    prior = load("matches",SOURCE)
    centers = load("deletion",DELETION)["centers_mm"]
    cases = []
    for repeat in (False,True):
        # No color input. Both layouts have the same center coordinates.
        rows = [x for _,_,x,_ in observations("A"*len(centers),centers,repeat)]
        if len(rows)!=prior["cases"][0]["tests"][0]["views"]//(4 if repeat else 1):
            raise ValueError("Scan count changed")
        cases.append(dict(repeat=repeat,views=len(rows),
                          tests=[evaluate(rows,*params) for params in (
                              (2.24,4.5,False),(2.26,4.47,False),(2.26,4.52,False),(2.26,4.47,True))]))
    return dict(schema="daedalus.jacket_tracking.v1",source_sha256=[SOURCE,DELETION],cases=cases,
                scope="Exact association maps on aligned scans. All 256 endpoint sign patterns per pair. "
                      "Counts describe a finite stress test, not error probabilities or decoded labels.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
