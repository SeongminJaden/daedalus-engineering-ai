"""Enumerate attainable pitch readings with bounded error on each visible center."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
import json

from scripts.workcell_jacket_deletion import ROOT

SOURCE = "0ca477a7f28a45282b37528187f8cf31b6bc2c30ec2f0a4fbb0759133b823895"
CUT = Fraction("13.5")


def reachable(distances, radius):
    """Track attainable minima and suprema. Only the strict short-gap test uses the supremum."""
    r = Fraction(str(radius))
    if r < 0 or any(d <= 2*r for d in distances):
        raise ValueError("Center order must be preserved")
    states = {(): (-r, r)}
    for d in distances:
        delta = CUT - Fraction(d)
        next_states = {}
        for prefix,(low,high) in states.items():
            # A short gap requires next_error < previous_error + delta.
            upper = high + delta
            if upper > -r:
                next_states[prefix+(1,)] = (-r,min(r,upper))
            lower = max(-r,low+delta)
            if lower <= r:
                next_states[prefix+(2,)] = (lower,r)
        states = next_states
    return set(states)


def evaluate(layout, centers, width, radius):
    frozen, expanded = defaultdict(set), defaultdict(set)
    records = []
    for start in range(len(layout)-width+1):
        for step in (1,-1):
            ids = list(range(start,start+width)[::step])
            for lost in range(width):
                v = ids[:lost]+ids[lost+1:]
                code = "".join(layout[i] for i in v)
                label = tuple(i%2 for i in v)
                gaps = [abs(centers[i]-centers[j]) for i,j in zip(v,v[1:])]
                nominal = tuple(1 if d<CUT else 2 for d in gaps)
                frozen[code,nominal].add(label)
                readings = reachable(gaps,radius)
                for g in readings:
                    expanded[code,g].add(label)
                records.append((code,label,readings))
    def summarize(table):
        wrong = abstain = certain = 0
        for code,label,readings in records:
            options = [table.get((code,g),set()) for g in readings]
            wrong += any(len(s)==1 and label not in s for s in options)
            abstain += any(len(s)!=1 for s in options)
            certain += all(s=={label} for s in options)
        return dict(always_correct=certain,can_mislabel=wrong,can_abstain=abstain)
    return dict(width=width,radius_mm=radius,views=len(records),
                frozen=summarize(frozen),bounded=summarize(expanded))


def study():
    raw = (ROOT/"workcell-jacket-deletion-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Changed deletion control")
    source = json.loads(raw)
    rows = [evaluate(source["layout"],source["centers_mm"],w,r)
            for w in range(4,9) for r in (0,2.24,2.25,2.26,3.)]
    return dict(schema="daedalus.jacket_localization.v1",source_sha256=SOURCE,cases=rows,
                scope="One missing detection, exact colors and independent bounded center errors. "
                      "Measured GLB centers. Gaps below 13.5 mm are short. Mislabel and abstention "
                      "counts may overlap across different feasible readings of the same view.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
