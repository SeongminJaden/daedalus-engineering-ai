"""Enumerate nominal sphere contacts along the eight serpentine scan legs."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_local import ROOT, archive, nearest, scene
from scripts.workcell_probe_route import route, inputs

PARENT = "87d49a176517f8e70df4b7674950c2906cab3b2f0cb06703894a7a8e93927249"


def summarize(xs, gaps):
    hits = np.flatnonzero(gaps<=0)
    runs = []
    for group in np.split(hits,np.flatnonzero(np.diff(hits)>1)+1):
        if len(group):
            runs.append([int(xs[group[0]]),int(xs[group[-1]])])
    i = gaps.argmin()
    return dict(contacts=len(hits),runs_x_mm=runs,min_gap_mm=float(gaps[i]),
                min_x_mm=int(xs[i]),stations=len(xs))


def scan(tri, baseline):
    low,high = tri.min(axis=1),tri.max(axis=1)
    records = []
    for lane,kind,start,end in route():
        if kind!="scan":
            continue
        x,y,z = start
        xs = np.arange(x,end[0]+np.sign(end[0]-x),np.sign(end[0]-x))
        gaps,counts = [],[]
        for group in np.array_split(xs,22):
            mask = ((low<=[group.max()+50,y+50,z+50]) &
                    (high>=[group.min()-50,y-50,z-50])).all(axis=1)
            local,lo,hi = tri[mask],low[mask],high[mask]
            for station in group:
                gap,count = nearest(local,lo,hi,np.array([station,y,z]),envelope=50)
                gaps.append(gap)
                counts.append(count)
        if lane==2:
            lookup = dict(zip(xs,gaps,strict=True))
            if any(abs(lookup[r["x_mm"]]-r["original"]["gap_mm"])>1e-9 for r in baseline):
                raise ValueError("Local reference mismatch")
        records.append(dict(lane=lane,z_mm=z,first_x_mm=x,last_x_mm=end[0],
                            **summarize(xs,np.array(gaps)),max_candidates=max(counts),
                            face_evaluations=len(xs)+sum(counts)))
    return records


def study(export):
    prior = archive("workcell-web-400-probe-local.json",PARENT)
    control = archive("workcell-web-400-probe-standoff.json",prior["profile_sha256"])
    sweep,_ = inputs()
    cases = {}
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = scene(path,sweep["sha256"][key])*1000
        cases[key] = scan(tri,control["cases"][key])
    return dict(schema="daedalus.probe_lanes.v1",parent_sha256=PARENT,cases=cases,
                scope="Nominal ball centers at 1 mm intervals. Runs are inclusive in scan order. "
                "No interpolation, registration perturbation, supports or transfers.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
