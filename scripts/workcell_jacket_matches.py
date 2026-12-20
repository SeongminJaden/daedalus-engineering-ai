"""Evaluate exact correspondence cues between two incomplete scans of a five-strand crop."""
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json

from scripts.workcell_jacket_two_views import ROOT, DELETION, PLACEMENT, observations, overlap_radius

SOURCE = "7f0d1972f435ec292c441e5495448321350d84387025d23a3e4de090e6e0a208"


def links(x):
    # Only scan-local index pairs are disclosed. Coordinates are exact before perturbation.
    return frozenset((i,j) for i,a in enumerate(x[:4]) for j,b in enumerate(x[4:]) if a==b)


def assess(layout,centers,radius):
    rows = list(observations(layout,centers,False))
    rivals = rows+list(observations(layout,centers,True))
    counts = [dict(matches=n,all_choices_resolve=0,some_choice_resolves=0,resolved_subsets=0,subsets=0) for n in range(4)]
    complete = 0
    for step,codes,x,labels in rows:
        shared = links(x)
        if len(shared)!=3:
            raise ValueError("Expected three shared strands")
        conflicts = {links(y) for sign,words,y,alt in rivals
                     if sign==step and labels!=alt and not codes.isdisjoint(words)
                     and overlap_radius(x,y)<=radius}
        complete += shared not in conflicts
        for row in counts:
            options = [not any(set(group)<=c for c in conflicts)
                       for group in combinations(shared,row["matches"])]
            row["all_choices_resolve"] += all(options)
            row["some_choice_resolves"] += any(options)
            row["resolved_subsets"] += sum(options)
            row["subsets"] += len(options)
    return dict(radius_mm=float(radius),views=len(rows),complete_map=complete,partial=counts)


def study():
    def load(key,expected):
        raw = (ROOT/f"workcell-jacket-{key}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=expected:
            raise ValueError("Changed scan controls")
        return json.loads(raw)
    prior = load("two-views",SOURCE)
    placements = load("placement",PLACEMENT)
    centers = load("deletion",DELETION)["centers_mm"]
    cases = []
    for control in prior["cases"]:
        layout, = [c["layout"] for c in placements["cases"] if c["indices"]==control["indices"]]
        rows = []
        for previous in control["different_unconfirmed"]:
            result = assess(layout,centers,Fraction(str(previous["radius_mm"])))
            if result["partial"][0]["all_choices_resolve"]!=previous["both"]:
                raise ValueError("Unconfirmed baseline changed")
            rows.append(result)
        cases.append(dict(indices=control["indices"],tests=rows))
    return dict(schema="daedalus.jacket_matches.v1",source_sha256=[SOURCE,PLACEMENT,DELETION],cases=cases,
                scope="True omissions differ. Rival explanations may repeat an omission. Positive matches "
                      "constrain scan-local pairs only. A complete map also rules out unreported matches. "
                      "Both label vectors must be unique for every shared substitution and center error.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
