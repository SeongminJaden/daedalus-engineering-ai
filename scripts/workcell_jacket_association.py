"""Propagate three-reference translation sets into synthetic cable associations."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json

from scripts.workcell_jacket_consensus import ERROR, ROOT, SHIFT, consensus
from scripts.workcell_jacket_registration import DELETION, bounds, links, observations

SOURCE = "4a2d24c7f3ac9fb155c81353a05ed5ab363fc662db75d867d54a1745448b4560"
RADIUS = 2.26


def windows(offset):
    groups = Counter()
    for errors in product((-ERROR,ERROR),repeat=6):
        a = [40*i+errors[i] for i in range(3)]
        b = [40*i+SHIFT+errors[i+3] for i in range(3)]
        b[0] += offset
        agree,spans = consensus(a,b,ERROR)
        shifts = [round(y-x,10) for x,y in zip(a,b)]
        strict = ((max(shifts)-2*ERROR,min(shifts)+2*ERROR),) if agree else ()
        groups["all",strict] += 1
        groups["two",tuple((round(lo,10),round(hi,10)) for lo,hi in spans)] += 1
    return groups


def classify(intervals,spans,truth):
    if not spans:
        return "registration_rejected"
    maps = {m for m,lo,hi in intervals if any(lo<=b+1e-10 and hi>=a-1e-10 for a,b in spans)}
    if not maps:
        return "no_map"
    if len(maps)>1:
        return "ambiguous"
    return "correct" if truth in maps else "wrong"


def assess(centers,repeat,offsets):
    groups = {offset:windows(offset) for offset in offsets}
    totals = {offset:{method:dict(correct=0,wrong=0,ambiguous=0,no_map=0,registration_rejected=0)
                      for method in ("all","two")} for offset in offsets}
    for _,_,x,_ in observations("A"*len(centers),centers,repeat):
        truth = links(x)
        for errors in product((-RADIUS,RADIUS),repeat=8):
            z = tuple(float(v)+e+(SHIFT if i>=4 else 0) for i,(v,e) in enumerate(zip(x,errors)))
            intervals = list(bounds(z,RADIUS))
            for offset,counts in groups.items():
                for (method,spans),weight in counts.items():
                    totals[offset][method][classify(intervals,spans,truth)] += weight
    return [dict(repeat=repeat,offset_mm=k,**v) for k,v in totals.items()]


def study():
    def load(name,digest):
        raw = (ROOT/f"workcell-jacket-{name}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Experiment input changed")
        return json.loads(raw)
    prior = load("consensus",SOURCE)
    centers = load("deletion",DELETION)["centers_mm"]
    offsets = [c["offset_mm"] for c in prior["cases"] if abs(c["offset_mm"])==0.1]
    cases = [case for repeat in (False,True) for case in assess(centers,repeat,offsets)]
    return dict(schema="daedalus.jacket_association.v1",source_sha256=[SOURCE,DELETION],
                radius_mm=RADIUS,cases=cases,scope="Synthetic endpoint patterns. All three landmarks "
                "versus at least two. Accept only one distinct strand map across the translation set.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
