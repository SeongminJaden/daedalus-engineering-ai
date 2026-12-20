"""Compare one scan with two aligned scans of the same five-strand window."""
from fractions import Fraction
from hashlib import sha256
import json

from scripts.workcell_jacket_joint_loss import ROOT, DELETION, SOURCE as PLACEMENT, readings, overlap_radius

SOURCE = "a50693dcbe0c58460fdcc6435a4ac0047d5386785c211ad42d5c55c2d24ff5ce"


def observations(layout, centers, repeat):
    for start in range(len(layout)-4):
        for step in (1,-1):
            ids = list(range(start,start+5))[::step]
            word = "".join(layout[i] for i in ids)
            for a in range(5):
                for b in range(5):
                    if (a==b)!=repeat:
                        continue
                    slots = [i for lost in (a,b) for i in range(5) if i!=lost]
                    codes = {"".join(s[i] for i in slots) for s in readings(word)}
                    coords = tuple(-step*Fraction(centers[ids[i]]) for i in slots)
                    labels = tuple(ids[i]%2 for i in slots)
                    yield step, codes, coords, labels


def compare(layout, centers, repeat, *, unknown=False):
    rows = list(observations(layout,centers,repeat))
    rivals = rows + list(observations(layout,centers,not repeat)) if unknown else rows
    radii = (Fraction("2.24"),Fraction("2.26"))
    counts = {r:dict(views=len(rows),first=0,both=0) for r in radii}
    for step,codes,x,labels in rows:
        limits = [None,None]
        for other,words,y,alt in rivals:
            if other!=step or alt==labels or codes.isdisjoint(words):
                continue
            threshold = overlap_radius(x,y)
            for i,n in enumerate((4,8)):
                if labels[:n]!=alt[:n] and (limits[i] is None or threshold<limits[i]):
                    limits[i]=threshold
        for r in radii:
            for k,v in zip(("first","both"),limits,strict=True):
                counts[r][k] += v is None or v>r
    return [dict(radius_mm=float(r),**v) for r,v in counts.items()]


def study():
    def load(name,digest):
        raw = (ROOT/f"workcell-jacket-{name}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed archive")
        return json.loads(raw)
    prior = load("direction",SOURCE)
    placements = load("placement",PLACEMENT)
    centers = load("deletion",DELETION)["centers_mm"]
    cases = []
    for key in ("original","selected"):
        c, = [row for row in placements["cases"] if row["indices"]==placements[key]]
        same = compare(c["layout"],centers,True)
        for row in same:
            old, = [v for v in prior["cases"] if v["indices"]==c["indices"] and v["radius_mm"]==row["radius_mm"]]
            if row["both"]!=old["modes"]["direction"]["guaranteed"]:
                raise ValueError("Repeated view differs from single-view bound")
        cases.append(dict(indices=c["indices"],same_missing=same,different_missing=compare(c["layout"],centers,False),
                          different_unconfirmed=compare(c["layout"],centers,False,unknown=True)))
    return dict(schema="daedalus.jacket_two_views.v1",source_sha256=[SOURCE,PLACEMENT,DELETION],cases=cases,
                scope="Known common direction, shared unknown translation, independently bounded center errors. "
                      "One shared substitution at most before deletion. Each scan omits one strand. "
                      "Omitted indices are hidden. Unconfirmed allows either omission relation in competing explanations. "
                      "First scores the first four visible labels. Both scores all eight observations.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
