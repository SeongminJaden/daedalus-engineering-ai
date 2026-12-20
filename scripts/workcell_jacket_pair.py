"""Place two distinct jacket landmarks for selective classification with one lost code."""
import argparse
from collections import defaultdict
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path

from scripts.workcell_jacket_dropout import ROOT, SOURCE, views
from scripts.workcell_jacket_landmark import MARK, fixture

SECOND = (193, 25, 196)


def variants(pattern):
    yield pattern
    for i, c in enumerate(pattern):
        for replacement in ("?AB" if c in "CD" else "?"):
            yield pattern[:i]+(replacement,)+pattern[i+1:]


def coverage(layout, width):
    possible = defaultdict(set)
    for crop, label in views(layout,width):
        for observed in variants(crop):
            possible[observed].add(label)
    # Measure each global corruption separately to avoid weighting crops by landmark count.
    conditions = {"clean":0, **{c+t:0 for c in "CD" if c in layout for t in "AB"}}
    erasures = [0]*width
    for crop,label in views(layout,width):
        for key in conditions:
            seen = crop if key=="clean" else tuple(key[1] if x==key[0] else x for x in crop)
            conditions[key] += possible[seen]=={label}
        for i in range(width):
            seen = crop[:i]+("?",)+crop[i+1:]
            erasures[i] += possible[seen]=={label}
    count = 2*(len(layout)-width+1)
    return dict(width=width,views=count,accepted=conditions,erased_slot=erasures,
                worst=min(*conditions.values(),*erasures))


def study(package=None):
    raw = (ROOT/"workcell-jacket-landmark-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Unexpected placement study")
    ref = json.loads(raw)
    a,b = dict.fromkeys(map(tuple,ref["base"]))
    palette = dict(A=a,B=b,C=MARK,D=SECOND)
    base = "".join("A" if tuple(c)==a else "B" for c in ref["base"])
    single = tuple(base[:2]+"C"+base[3:])
    cases = []
    for i,j in combinations(range(len(base)),2):
        layout = base[:i]+"C"+base[i+1:j]+"D"+base[j+1:]
        rows = [coverage(tuple(layout),w) for w in range(1,9)]
        minimum = next((r["width"] for r in rows if r["worst"]==r["views"]),None)
        cases.append(dict(indices=[i,j],layout=layout,minimum_width=minimum,
                          worst_accepted=[r["worst"] for r in rows]))
    best = min(cases,key=lambda c:(c["minimum_width"] or 9, -c["worst_accepted"][2], c["indices"]))
    colors = tuple(palette[k] for k in best["layout"])
    blob,rays = fixture(colors)
    if package:
        with package.open("xb") as f:
            f.write(blob)
    return dict(schema="daedalus.jacket_pair.v1",source_sha256=SOURCE,base=base,cases=cases,
                selected=best["indices"],fixture_sha256=sha256(blob).hexdigest(),rays=rays,
                single_control=[coverage(single,w) for w in range(1,9)],
                scores=[coverage(tuple(best["layout"]),w) for w in range(1,9)],
                scope="Synthetic controls. Equal crop starts and scan directions. Permit one erased "
                      "slot or one landmark read as A or B. Accept only unanimous class sequences. "
                      "Minimize full-coverage width, then maximize worst width-three coverage, then "
                      "use lexicographic placement. No geometry or pose cues.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fixture",type=Path)
    print(json.dumps(study(parser.parse_args().fixture),indent=2,allow_nan=False))
