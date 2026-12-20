"""Test confusion between the two jacket landmarks without moving their positions."""
from collections import defaultdict
from hashlib import sha256
import json

from scripts.workcell_jacket_pair import ROOT, variants, views

SOURCE = "ffd1d813ed86524456adf136b671bce2b4fcbafc0b0dec1ed082d71befa5b4bb"


def confuse(crop, key):
    return tuple(key[1] if x==key[0] else x for x in crop)


def classify(layout, width, *, extended):
    lookup = defaultdict(set)
    samples = list(views(tuple(layout),width))
    for crop,label in samples:
        for observed in variants(crop):
            lookup[observed].add(label)
        if extended:
            for key in ("CD","DC"):
                lookup[confuse(crop,key)].add(label)
    rows = {}
    for key in ("clean","CA","CB","DA","DB","CD","DC",*range(width)):
        counts = dict(correct=0,wrong=0,ambiguous=0,unseen=0)
        for crop,label in samples:
            if isinstance(key,int):
                seen = crop[:key]+("?",)+crop[key+1:]
            else:
                seen = crop if key=="clean" else confuse(crop,key)
            labels = lookup.get(seen)
            if not labels:
                counts["unseen"] += 1
            elif len(labels)>1:
                counts["ambiguous"] += 1
            else:
                counts["correct" if label in labels else "wrong"] += 1
        rows[f"erase_{key}" if isinstance(key,int) else key] = counts
    return dict(width=width,views=len(samples),worst_correct=min(r["correct"] for r in rows.values()),
                conditions=rows)


def study():
    raw = (ROOT/"workcell-jacket-pair-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Unexpected placement archive")
    ref = json.loads(raw)
    if sha256((ROOT/"jacket-pair.glb").read_bytes()).hexdigest()!=ref["fixture_sha256"]:
        raise ValueError("Changed local fixture")
    selected, = [r for r in ref["cases"] if r["indices"]==ref["selected"]]
    layout = selected["layout"]
    frozen = [classify(layout,w,extended=False) for w in range(1,9)]
    for old,new in zip(ref["scores"],frozen,strict=True):
        counts = new["conditions"]
        if any(counts[k]["correct"]!=v for k,v in old["accepted"].items()) or any(
                counts[f"erase_{i}"]["correct"]!=v for i,v in enumerate(old["erased_slot"])):
            raise ValueError("Frozen scores changed")
    placements = []
    for candidate in ref["cases"]:
        results = [classify(candidate["layout"],w,extended=True) for w in range(1,9)]
        if candidate==selected:
            expanded = results
        placements.append(dict(indices=candidate["indices"],minimum_width=next(
            (r["width"] for r in results if r["worst_correct"]==r["views"]),None)))
    return dict(schema="daedalus.jacket_confusion.v1",source_sha256=SOURCE,layout=layout,
                frozen=frozen,expanded=expanded,placements=placements,
                scope="Synthetic observations. CD means C read as D, DC means D read as C. "
                      "Only one code changes. Erased slots retain position. Evaluate all contiguous "
                      "views in both directions, including views outside the changed strand.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
