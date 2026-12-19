"""Bound the circular mean before scoring a pair of observed tray edges."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_edge_pair import ROOT, evaluate, observe, paired_choice, select


def measure(nominal, observed, edge, measured):
    spans = np.linalg.norm(observed[[8,6]]-observed[[0,2]],axis=1)*1e6
    return dict(**observe(nominal,observed,edge,measured), diagonal_um=spans.tolist())


def bound(edges, error_um, marker_um=0.):
    lengths = np.array([e["length_um"] for e in edges])
    turns = np.array([e["edge_turn_urad"] for e in edges])*1e-6
    offsets = np.array(edges[0]["signed_errors_urad"])*1e-6
    if (len(edges)!=2 or offsets.shape!=(2,) or not np.isfinite([lengths,turns,offsets]).all()
            or not np.isfinite(error_um) or error_um<0 or np.any(lengths<=2*error_um)):
        raise ValueError("Expected two resolvable edges and a finite nonnegative endpoint bound")
    uncertainty = np.arcsin(2*error_um/lengths)
    separation = np.angle(np.exp(1j*(turns[1]-turns[0])))
    if abs(separation)+uncertainty.sum() >= np.pi-1e-12:
        return dict(choice=None, ambiguous=True, reason="possible_antipodes")
    # The equal-weight mean bisects the shorter arc. Its interval is unwrapped around edge 0.
    center = turns[0]+separation/2
    half = uncertainty.mean()
    distance = abs((offsets.mean()-separation/2+np.pi/2)%np.pi-np.pi/2)
    if not np.isfinite(marker_um) or marker_um < 0:
        raise ValueError("Invalid marker error")
    shift = 0.
    if marker_um:
        spans = np.asarray(edges[0]["diagonal_um"])
        if spans.shape!=(2,) or not np.isfinite(spans).all() or min(spans)<=2*marker_um:
            raise ValueError("Unresolvable marker spans")
        shift = np.arcsin(2*marker_um/spans).mean()
    # A tie occurs at coincident directions or at either circular bisector.
    tied = abs(np.angle(np.exp(1j*(offsets[0]-offsets[1])))) <= 2*shift+1e-12
    ambiguous = bool(tied or distance<=half+shift+1e-12)
    return dict(choice=None if ambiguous else paired_choice(edges,[0.,0.])["paired"],
                ambiguous=ambiguous, bisector_shift_urad=float(shift*1e6), interval_urad=[float(x*1e6) for x in (center-half,center+half)],
                bisector_distance_urad=None if tied else float(distance*1e6))


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    sides = [select(raw,visual,selector=measure,opposite=s) for s in (False,True)]
    rows = [dict(error_um=d,trays={g:bound([s[g] for s in sides],d) for g in sides[0]})
            for d in (0,1,2,5,10,20,25,50)]
    joint = [dict(error_um=d,trays={g:bound([s[g] for s in sides],d,d) for g in sides[0]})
             for d in (0,.25,.5,1,2,5,10,20,25,50)]
    reference = evaluate(visual,candidate=candidate)
    control, = (c for c in reference["cases"] if c["limit_um"]==5)
    for row in rows+joint:
        scores = []
        for tray in control["visual"]:
            choice = row["trays"][tray["tray"]]["choice"]
            if choice is not None:
                scores.append(tray["options"][choice])
        row.update(assessed=5*len(scores),clear=sum(s["always_clear"] for s in scores),
                   minimum_um=min((s["minimum_um"] for s in scores),default=None))
    metadata = {k:reference[k] for k in ("source_sha256","visual_sha256","collision_sha256","matches_web_400","diameter_mm")}
    return dict(schema="daedalus.workcell_edge_interval.v1", **metadata, cases=rows, joint_cases=joint,
                scope="Independent planar disks at corrected edge endpoints. Fixed diagonals in cases. In joint_cases marker centers have the same disk radius as edge endpoints for selection only. Clearance scores use nominal observations. "
                      "Defer uncertain choices before evaluating the 5 um translation bound. "
                      "Unassessed targets contribute no clearance claim.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
