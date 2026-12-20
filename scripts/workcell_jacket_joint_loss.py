"""Test one missing detection and a possible surviving landmark substitution together."""
from fractions import Fraction
from hashlib import sha256
import json

from scripts.workcell_jacket_placement import ROOT, DELETION, RADIUS, views, overlap_radius

SOURCE = "089bed4d35b79d4c9fb93354733f4585c3514d16951ea9748838105a5b8807e4"
ERRORS = ("CA","CB","CD","DA","DB","DC")


def readings(word):
    return {word, *(word.replace(a,b) for a,b in ERRORS)}


def assess(layout, centers, radius, width=5):
    crops = list(views(layout,centers,width))
    conditions = {k:dict(affected=0,resolved=0,resolved_affected=0) for k in ("clean",*ERRORS)}
    guaranteed = baseline = 0
    for word,label,x,_ in crops:
        alternatives = {other for other,alt,y,_ in crops
                        if alt!=label and overlap_radius(x,y)<=radius}
        baseline += word not in alternatives
        ambiguous = {seen for other in alternatives for seen in readings(other)}
        guaranteed += not (readings(word) & ambiguous)
        for key,counts in conditions.items():
            seen = word if key=="clean" else word.replace(*key)
            counts["affected"] += seen!=word
            counts["resolved"] += seen not in ambiguous
            counts["resolved_affected"] += seen!=word and seen not in ambiguous
    return dict(radius_mm=float(radius),views=len(crops),deletion_only=baseline,
                guaranteed_across_substitutions=guaranteed,conditions=conditions)


def study():
    raw = (ROOT/"workcell-jacket-placement-v1.json").read_bytes()
    base = (ROOT/"workcell-jacket-deletion-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE or sha256(base).hexdigest()!=DELETION:
        raise ValueError("Changed geometry or placements")
    ref = json.loads(raw)
    centers = json.loads(base)["centers_mm"]
    rows = []
    for key in ("original","selected"):
        case, = [r for r in ref["cases"] if r["indices"]==ref[key]]
        tests = [assess(case["layout"],centers,r) for r in (Fraction(0),Fraction("2.24"),RADIUS)]
        if case["resolved_and_total"][1]!=[tests[-1]["deletion_only"],tests[-1]["views"]]:
            raise ValueError("Deletion baseline differs")
        ideal = assess(case["layout"],[103-9*i for i in range(8)],Fraction(0))
        rows.append(dict(indices=case["indices"],layout=case["layout"],tests=tests,
                         ideal_pitch_exact_centers=ideal))
    return dict(schema="daedalus.jacket_joint_loss.v1",source_sha256=SOURCE,geometry_sha256=DELETION,
                cases=rows,scope="Nominal width five, one deletion, both directions. At most one "
                      "remaining C or D is read as another palette color. Each condition counts "
                      "views resolved for every allowed center error and unknown common translation. "
                      "Reject nonunique label vectors. Synthetic fixtures only.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
