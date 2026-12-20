"""Resolve missing jacket labels using continuous centers with an unknown translation."""
from fractions import Fraction
from hashlib import sha256
import json

from scripts.workcell_jacket_localization import ROOT, SOURCE as DELETION, evaluate as binned_lookup

SOURCE = "a4002eec3681f5523ba5e518c4492a0f4bd24c3f97040f6b71ccd01d603aa50b"


def overlap_radius(x, y):
    """Both candidate views may move by the same radius per center."""
    delta = [Fraction(a)-Fraction(b) for a,b in zip(x,y,strict=True)]
    if not delta:
        raise ValueError("Expected visible centers")
    return (max(delta)-min(delta))/4


def views(layout, centers, width):
    for start in range(len(layout)-width+1):
        for step in (1,-1):
            ids = list(range(start,start+width)[::step])
            for lost in range(width):
                v = ids[:lost]+ids[lost+1:]
                yield ("".join(layout[i] for i in v), tuple(i%2 for i in v),
                       tuple(-step*Fraction(centers[i]) for i in v), v)


def evaluate(layout, centers, width, prior):
    rows = list(views(layout,centers,width))
    conflicts = []
    for code,label,x,ids in rows:
        alternatives = [(overlap_radius(x,y),other) for c,l,y,other in rows if code==c and label!=l]
        if alternatives:
            radius,other = min(alternatives)
            conflicts.append((radius,ids,other))
    results = []
    for row in prior:
        if row["width"]!=width:
            continue
        radius = Fraction(str(row["radius_mm"]))
        if min(abs(a-b) for a,b in zip(centers,centers[1:]))<=2*radius:
            raise ValueError("Potential detection reordering")
        count = len(rows)-sum(r<=radius for r,_,_ in conflicts)
        binary = row["bounded"]["always_correct"]
        if len(rows)!=row["views"] or count<binary:
            raise ValueError("Coordinate comparison inconsistent with binned control")
        results.append(dict(radius_mm=float(radius),continuous=count,binned=binary))
    witness = None
    if conflicts:
        radius,a,b = min(conflicts)
        witness = dict(radius_mm=float(radius),first=a,second=b)
    return dict(width=width,views=len(rows),first_overlap=witness,results=results)


def study():
    base = (ROOT/"workcell-jacket-deletion-v1.json").read_bytes()
    prior = (ROOT/"workcell-jacket-localization-v1.json").read_bytes()
    if sha256(base).hexdigest()!=DELETION or sha256(prior).hexdigest()!=SOURCE:
        raise ValueError("Changed geometry or localization controls")
    data = json.loads(base)
    rows = json.loads(prior)["cases"]
    cases = [evaluate(data["layout"],data["centers_mm"],w,rows) for w in range(4,9)]
    ideal = [103-9*i for i in range(8)]
    nominal = [evaluate(data["layout"],ideal,w,[binned_lookup(data["layout"],ideal,w,2.25)])
               for w in range(4,9)]
    return dict(schema="daedalus.jacket_relative.v1",source_sha256=SOURCE,geometry_sha256=DELETION,
                cases=cases,ideal_pitch_boundary=nominal,scope="Synthetic colors and GLB centers with known scale. One missing detection. "
                "Both directions and unknown common translation. Count views whose visible labels are "
                "unique under every bounded center perturbation. Equality admits overlap.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
