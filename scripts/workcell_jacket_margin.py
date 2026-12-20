"""Maximize the worst lateral execution margin for a fixed number of blade commands."""
from fractions import Fraction
from hashlib import sha256
import json

from scripts.workcell_jacket_commands import DATA, cover

SOURCE = "2e371a64088512551a0514fb619a0cf8a5ae5297bb9127dbbbc7ed173abf9a40"


def optimize(intervals,cap):
    if not intervals or cap<1:
        raise ValueError("Expected intervals and a positive command count")
    ranges = [(Fraction(a),Fraction(b)) for a,b in intervals]
    def feasible(e):
        commands = cover([(a+e,b-e) for a,b in ranges])["commands"]
        return commands if commands and len(commands)<=cap else None
    if not feasible(0):
        return dict(cap=cap,margin_mm=None,commands=None)
    # A group's best margin is half the difference of two original endpoints.
    upper = min((b-a)/2 for a,b in ranges)
    candidates = sorted({(b-a)/2 for a,_ in ranges for _,b in ranges if 0<=b-a<=2*upper})
    lo,hi = 0,len(candidates)
    while hi-lo>1:
        mid = (lo+hi)//2
        if feasible(candidates[mid]):
            lo = mid
        else:
            hi = mid
    margin = candidates[lo]
    commands = feasible(margin)
    return dict(cap=cap,margin_mm=float(margin),
                commands=[dict(bins=c["bins"],shift_mm=float(c["shift_mm"])) for c in commands])


def study():
    raw = (DATA/"workcell-jacket-commands-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Command table changed")
    prior = json.loads(raw)
    report = dict(schema="daedalus.jacket_margin.v1",source_sha256=SOURCE,job=400,
                  scope="Continuous lateral command values, exact axial bin identification. "
                        "A bounded additive Z error applies to the entire two-blade head.")
    for key in ("source","export"):
        fine = prior[key]["fine_intervals_mm"]
        rows = []
        for step in (2,1):
            bins = [(max(a for a,b in fine[i:i+step]),min(b for a,b in fine[i:i+step]))
                    for i in range(0,len(fine),step)]
            designs = [optimize(bins,k) for k in ((1,) if key=="source" else (8,9,10,12))]
            checks = []
            for um in (0.01,0.1,0.25,0.5,1.0):
                c = cover([(a+um/1000,b-um/1000) for a,b in bins])
                checks.append(dict(error_um=um,empty_bins=c["infeasible"],
                                   minimum_commands=len(c["commands"]) if c["commands"] else None))
            rows.append(dict(bin_count=len(bins),designs=designs,checks=checks))
        report[key] = rows
    return report


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
