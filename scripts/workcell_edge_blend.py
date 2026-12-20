"""Blend observed four-corner yaw with a pair of independent tray edges."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_corner_yaw import ROOT, classify, controls, evaluate, interpolate, replay, select, witnesses
from scripts.workcell_edge_pair import observe


def edge_reference(edges, radius):
    lengths = np.array([e["length_um"] for e in edges])
    turns = np.array([e["edge_turn_urad"] for e in edges])*1e-6
    if (len(edges)!=2 or not np.isfinite([lengths,turns]).all() or not np.isfinite(radius)
            or radius<0 or min(lengths)<=2*radius):
        raise ValueError("Two resolvable edges required")
    half = np.arcsin(2*radius/lengths).mean()
    separation = np.angle(np.exp(1j*(turns[1]-turns[0])))
    if abs(separation)+2*half>=np.pi-1e-12:
        raise ValueError("Edge mean can be ambiguous")
    angle = turns[0]+separation/2
    c,s = np.cos(angle),np.sin(angle)
    return np.array([[c,s],[-s,c]]),half


def sweep(raw,visual,selected,candidate):
    sides = [select(raw,visual,selector=observe,opposite=side) for side in (False,True)]
    edges = {g:[s[g] for s in sides] for g in sides[0]}
    for weight in (0.,.25,.5,.75,1.):
        separation = {}
        def rotation(group,corner):
            ref,_ = edge_reference(edges[group],0.)
            relative = corner.T@ref
            separation[group] = float(np.arctan2(relative[0,1],relative[0,0]))
            return interpolate(corner,ref,weight)

        def equivalent_span(group,span,radius):
            if radius == 0 or weight == 0:
                return span
            _,edge_half = edge_reference(edges[group],radius)
            if span<=2*radius:
                raise ValueError("Unresolved corner rotation")
            corner_half = np.arcsin(2*radius/span)
            if abs(separation[group])+edge_half+corner_half >= np.pi-1e-12:
                raise ValueError("Blend may cross angular branch")
            half = (1-weight)*corner_half+weight*edge_half
            return 2*radius/np.sin(half)

        rows = evaluate(raw,visual,selected,candidate,rotation_override=rotation,span_override=equivalent_span)
        yield weight,rows,separation


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = witnesses(visual,candidate=candidate)
    records = report["records"]
    trials = replay(raw,visual,[r for w in records for r in controls(w)],candidate)
    active = [i for i in range(len(records)) if classify(trials[4*i:4*i+4])["combined_only"]]
    selected = [records[i] for i in active]
    cases = []
    for weight,rows,separation in sweep(raw,visual,selected,candidate):
        cases.append(dict(edge_weight=weight,records=[
            dict(witness_index=i,tray=records[i]["tray"],minimum_um=[min(x["margins_um"]) for x in row])
            for i,row in zip(active,rows,strict=True)]))
    keys = ("source_sha256","visual_sha256","collision_sha256","matches_web_400")
    return dict(schema="daedalus.workcell_edge_blend.v1",**{k:report[k] for k in keys},
                edge_minus_corner_urad={g:a*1e6 for g,a in separation.items()},radii_um=[0,1,2,5],cases=cases,
                scope="Nominal CAD associations and fixed tray center. Yaw uses visual corners and opposite "
                      "visual edges only. Equal radius disks on corrected endpoints. Retrospective translations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
