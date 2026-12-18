"""Compare single-edge and circular mean marker choices under one disturbed edge."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_edge_rule import ROOT, choose, evaluate, select


def observe(nominal, observed, edge, measured):
    return dict(**choose(nominal, observed, edge, measured),
                length_um=float(np.linalg.norm(measured[1]-measured[0])*1e6))


def decide(edges, disturbed, displacement):
    offsets = [0., 0.]
    offsets[disturbed] = displacement
    return paired_choice(edges, offsets, disturbed)


def paired_choice(edges, offsets, disturbed=0):
    turns = np.array([e["edge_turn_urad"] for e in edges])*1e-6
    diagonals = turns[0] + np.array(edges[0]["signed_errors_urad"])*1e-6
    turns += [np.arctan2(2*d, e["length_um"]) for e,d in zip(edges,offsets,strict=True)]
    resultant = np.exp(1j*turns).sum()
    if abs(resultant) < 1e-12:
        raise ValueError("Opposed edge directions have no unique mean")
    def nearest(angle):
        return int(np.abs(np.angle(np.exp(1j*(diagonals-angle)))).argmin())
    return dict(single=nearest(turns[disturbed]), paired=nearest(np.angle(resultant)))


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    sides = [select(source, visual, selector=observe, opposite=s) for s in (False,True)]
    observations = {g:[s[g] for s in sides] for g in sides[0]}
    choices = [(g,i,d,decide(edges,i,d)) for g,edges in observations.items()
               for i in (0,1) for d in (0.,-1.,1.,-2.,2.,-5.,5.)]
    reference = evaluate(visual, candidate=candidate)
    control, = (c for c in reference["cases"] if c["limit_um"]==5)
    options = {r["tray"]:r["options"] for r in control["visual"]}
    rows = []
    for g,i,d,choice in choices:
        result = dict(tray=g, edge=i, endpoint_um=d)
        for key,j in choice.items():
            selected = options[g][j]
            result[key] = dict(choice=j, minimum_um=selected["minimum_um"], clear=selected["always_clear"])
        rows.append(result)
    metadata = {k:reference[k] for k in ("source_sha256","visual_sha256","collision_sha256","matches_web_400","diameter_mm")}
    return dict(schema="daedalus.workcell_edge_pair.v1", **metadata, observations=observations, rows=rows,
                scope="Opposing perpendicular offsets after correction on one top edge, minimum Z (0) or "
                      "maximum Z (1). Compare that edge alone against the circular mean. Each score covers "
                      "five targets on the affected tray over both translation paths through 5 um.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
