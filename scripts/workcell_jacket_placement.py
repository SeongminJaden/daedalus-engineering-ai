"""Choose two jacket marks for deletion tolerance while retaining width-five color recovery."""
import argparse
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

from scripts.workcell_jacket_confusion import classify, SOURCE as PAIR
from scripts.workcell_cable_codes import PALETTE
from scripts.workcell_jacket_pair import MARK, SECOND, fixture
from scripts.workcell_jacket_relative import ROOT, DELETION, views, overlap_radius

RADIUS = Fraction("2.26")


def assess(layout, centers):
    recognition = classify(layout,5,extended=True)
    scores = []
    for width in range(4,9):
        rows = list(views(layout,centers,width))
        resolved = sum(not any(code==other and label!=alt and overlap_radius(x,y)<=RADIUS
                               for other,alt,y,_ in rows) for code,label,x,_ in rows)
        scores.append([resolved,len(rows)])
    return dict(width_five_code_pass=recognition["worst_correct"]==recognition["views"],
                width_three_code_minimum=classify(layout,3,extended=True)["worst_correct"],
                resolved_and_total=scores)


def floor_score(row):
    return min(Fraction(a,b) for a,b in row["resolved_and_total"])


def study(output=None):
    pair = (ROOT/"workcell-jacket-pair-v1.json").read_bytes()
    base = (ROOT/"workcell-jacket-deletion-v1.json").read_bytes()
    if sha256(pair).hexdigest()!=PAIR or sha256(base).hexdigest()!=DELETION:
        raise ValueError("Unexpected local controls")
    controls = json.loads(pair)
    centers = json.loads(base)["centers_mm"]
    rows = [dict(indices=c["indices"],layout=c["layout"],**assess(c["layout"],centers))
            for c in controls["cases"]]
    eligible = [r for r in rows if r["width_five_code_pass"]]
    best = max(map(floor_score,eligible))
    winners = [r for r in eligible if floor_score(r)==best]
    chosen = min(winners,key=lambda r:r["indices"])
    palette = dict(A=PALETTE[0],B=PALETTE[1],C=MARK,D=SECOND)
    blob,rays = fixture(tuple(palette[k] for k in chosen["layout"]))
    if output:
        with output.open("xb") as f:
            f.write(blob)
    return dict(schema="daedalus.jacket_placement.v1",source_sha256=[PAIR,DELETION],
                original=controls["selected"],selected=chosen["indices"],ties=[r["indices"] for r in winners],
                fixture_sha256=sha256(blob).hexdigest(),rays=rays,radius_mm=float(RADIUS),
                widths=list(range(4,9)),cases=rows,
                scope="Two separate tests. Require every width-five crop to survive one code error "
                      "as in the expanded lookup. Maximize minimum resolved fraction after one "
                      "deletion with exact remaining codes, unknown translation and bounded center "
                      "errors. Break ties by index order. Local synthetic geometry only.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture",type=Path)
    print(json.dumps(study(parser.parse_args().fixture),indent=2,allow_nan=False))
