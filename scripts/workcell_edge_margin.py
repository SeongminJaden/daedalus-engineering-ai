"""Perturb corrected edge endpoints on either side of the nearest angular decision boundary."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_edge_rule import ROOT, choose, evaluate, select


def probe(nominal, observed, edge, measured):
    base = choose(nominal, observed, edge, measured)
    a,b = np.array(base["signed_errors_urad"])*1e-6
    if abs(np.sin((a-b)/2)) < 1e-12:
        return dict(**base, boundary_urad=None, endpoint_um=None, trials=[])
    # Both bisectors are equivalent modulo pi. Use the nearest to the current edge.
    angle = (a+b+np.pi)%(2*np.pi)/2-np.pi/2
    if abs(np.cos(angle)) < 1e-12:
        return dict(**base, boundary_urad=float(angle*1e6), endpoint_um=None, trials=[])
    vector = measured[1]-measured[0]
    length = np.linalg.norm(vector)
    normal = np.array([-vector[1],vector[0]])/length
    threshold = length*np.tan(angle)/2
    trials = []
    for factor in (.99,1.01):
        offset = threshold*factor*normal
        for mode, change in (("common",[offset,offset]),("opposing",[-offset,offset])):
            decision = choose(nominal,observed,edge,measured+change)
            trials.append(dict(mode=mode, factor=factor, choice=decision["choice"]))
    return dict(**base, boundary_urad=float(angle*1e6), endpoint_um=float(abs(threshold)*1e6), trials=trials)


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    decisions = select(source,visual,selector=probe)
    valid = [g for g,r in decisions.items() if r["endpoint_um"] is not None]
    if not valid:
        raise ValueError("No distinguishable marker directions")
    tray = min(valid, key=lambda g:decisions[g]["endpoint_um"])
    reference = evaluate(visual, candidate=candidate)
    cases = []
    for c in reference["cases"]:
        def count(choice):
            return sum(r["options"][choice if r["tray"]==tray else decisions[r["tray"]]["choice"]]["always_clear"]
                       for r in c["visual"])
        original = decisions[tray]["choice"]
        options, = (r["options"] for r in c["visual"] if r["tray"] == tray)
        before, after = (np.array(options[i]["target_margins_um"]) for i in (original,1-original))
        cases.append(dict(limit_um=c["limit_um"], original=count(original), switched=count(1-original),
                          tray_minimum_um=float(before.min()), alternate_minimum_um=float(after.min()),
                          lost=np.flatnonzero((before>0)&(after<=0)).tolist(),
                          gained=np.flatnonzero((before<=0)&(after>0)).tolist()))
    keys = ("source_sha256","visual_sha256","collision_sha256","matches_web_400","diameter_mm")
    return dict(schema="daedalus.workcell_edge_margin.v1", **{k:reference[k] for k in keys},
                decisions=decisions, smallest_margin_tray=tray, cases=cases,
                scope="Equal perpendicular perturbations after camera correction. Only the most sensitive "
                      "tray changes in the score comparison. Common translations preserve edge direction.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
