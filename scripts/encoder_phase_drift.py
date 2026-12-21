"""Accumulate signed count deficits under deterministic per-turn phase advances."""
from collections import defaultdict
from fractions import Fraction
import hashlib
import json

from scripts.encoder_phase_fraction import ROOT, SLOTS

PARENT = "98e7bb9fb8e5becc860efd635c96b66bdf70206b40d7a63f1405647b4885637d"
COUNTS = 4*SLOTS


def accumulate(intervals, turns, step):
    """Partition initial phases by translating each half-open interval around the circle."""
    if not intervals or turns<1 or intervals[0]["start"]!=0 or intervals[-1]["end"]!=1:
        raise ValueError("Expected a full phase period and positive turns")
    changes = defaultdict(int)
    changes[0] = changes[1] = 0
    mean = Fraction(0)
    prev = 0
    for row in intervals:
        a,b = Fraction(row["start"]),Fraction(row["end"])
        if a != prev or b<=a or not 0<=row["count"]<=COUNTS:
            raise ValueError("Invalid phase partition")
        prev = b
        loss = COUNTS-row["count"]
        mean += loss*(b-a)*turns
        if loss==0:
            continue
        for i in range(turns):
            left = (a-i*step)%1
            right = left+b-a
            changes[left] += loss
            if right>1:
                changes[1] -= loss
                changes[0] += loss
                right -= 1
            changes[right] -= loss
    current = 0
    histogram = defaultdict(Fraction)
    cuts = sorted(changes)
    for lo,hi in zip(cuts,cuts[1:]):
        current += changes[lo]
        histogram[current] += hi-lo
    if current+changes[1] or sum(k*v for k,v in histogram.items())!=mean:
        raise ValueError("Accumulated phase integral changed")
    return dict(step=str(step),fraction_by_lost_count={str(k):float(v) for k,v in sorted(histogram.items())},
                any_loss_fraction=float(1-histogram.get(0,0)),mean_deficit_deg=float(mean*360/COUNTS),
                max_deficit_deg=max(histogram)*360/COUNTS)


def study():
    raw = (ROOT/"encoder-web-615-phase.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Changed single-turn archive")
    rows = []
    for row in json.loads(raw)["rows"]:
        if row["exposure_us"] in (4.,4.39,5.,10.):
            rows.append(dict(scene=row["scene"],exposure_us=row["exposure_us"],
                             trials=[accumulate(row["intervals"],100,s) for s in
                                     (Fraction(0),Fraction(1,1024),Fraction(1,100))]))
    return dict(schema="daedalus.encoder_phase_drift.v1",parent_sha256=PARENT,turns=100,rows=rows,
                scope="Uniform initial phase. Add a fixed fraction of one sample between independently "
                      "decoded turns. Phase is constant within each turn. No index reset, jitter or hardware.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
