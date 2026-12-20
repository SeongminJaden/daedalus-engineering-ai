"""Evaluate a fixed jacket lookup when the third color is missing or misread."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.workcell_jacket_scan import scan
from scripts.workcell_jacket_windows import ROOT, sequence

SOURCE = "14f79d115629342f346e8d8cd9372b4eaeedd7dfe2bee000af2d31f300f18caa"


def views(colors, width):
    if not 1 <= width <= len(colors):
        raise ValueError("Invalid width")
    for start in range(len(colors)-width+1):
        for step in (1,-1):
            ids = range(start,start+width)[::step]
            yield tuple(colors[i] for i in ids), ids[0]%2


def predict(table, observation, mark, robust):
    labels = {label for pattern,label in table if all(
        actual == expected or actual is None or (robust and expected == mark)
        for actual,expected in zip(observation,pattern,strict=True))}
    return next(iter(labels)) if len(labels)==1 else None


def trial(colors, mark, width, replacement, robust):
    table = list(views(colors,width))
    counts = dict(correct=0,wrong=0,abstain=0)
    affected = 0
    for pattern,label in table:
        affected += mark in pattern
        observed = tuple(replacement if c==mark else c for c in pattern)
        decision = predict(table,observed,mark,robust)
        counts["abstain" if decision is None else "correct" if decision==label else "wrong"] += 1
    return dict(width=width,views=len(table),contains_mark=affected,**counts)


def study():
    raw = (ROOT/"workcell-jacket-landmark-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Unexpected placement study")
    ref = json.loads(raw)
    row, = [r for r in ref["cases"] if r["index"]==2]
    f = row["fixture"]
    with ZipFile(ROOT/"jacket-landmark-controls.zip") as archive:
        blob = archive.read(f["name"])
    if sha256(blob).hexdigest()!=f["sha256"]:
        raise ValueError("Unexpected fixture")
    scene = trimesh.load_scene(BytesIO(blob),file_type="glb",process=False)
    hits = scan(scene,np.arange(5,200,5)/1000)
    colors = sequence(dict(hits,stations=39))
    mark = tuple(ref["landmark"])
    a,b = dict.fromkeys(map(tuple,ref["base"]))
    if colors.count(mark)!=1 or colors[2]!=mark or set(colors)!={a,b,mark}:
        raise ValueError("Unexpected observed palette")
    cases = []
    for name,replacement in (("clean",mark),("unknown",None),("as_A",a),("as_B",b)):
        for robust in (False,True):
            cases.append(dict(condition=name,allow_hidden_mark=robust,
                              scores=[trial(colors,mark,w,replacement,robust) for w in range(3,9)]))
    return dict(schema="daedalus.jacket_dropout.v1",source_sha256=SOURCE,fixture_sha256=f["sha256"],
                cases=cases,scope="Synthetic strand 2. Fixed clean lookup. Equal contiguous starts "
                "and both directions. Unknown retains its slot. The conservative rule also admits "
                "a hidden mark at any expected mark position. All other slots are read exactly.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
