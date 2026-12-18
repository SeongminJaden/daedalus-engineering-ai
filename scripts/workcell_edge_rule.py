"""Choose the registration diagonal whose rotation best matches an independent tray edge."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_length_rule import (
    CHECK, ORIGIN, RADIUS, ROOT, ROSTER, alternate, centres, evaluate, fit, invert, load, score,
)


def turn(nominal, observed):
    a, b = nominal[1]-nominal[0], observed[1]-observed[0]
    if not np.isfinite([a,b]).all() or min(np.linalg.norm(a),np.linalg.norm(b)) <= 0:
        raise ValueError("Expected finite nonzero marker spans")
    return np.arctan2(a[0]*b[1]-a[1]*b[0], a@b)


def choose(nominal, observed, edge, measured):
    reference = turn(edge, measured)
    errors = np.array([turn(nominal[p],observed[p]) for p in ([0,8],[2,6])])-reference
    errors = np.arctan2(np.sin(errors),np.cos(errors))
    return dict(edge_turn_urad=float(reference*1e6), signed_errors_urad=(errors*1e6).tolist(),
                choice=int(np.abs(errors).argmin()))


def select(source, visual, *, selector=choose, opposite=False):
    design = load(source)
    points = np.vstack([m.vertices for m in load(visual).dump()])
    keys = sorted(ROSTER)
    nominal = np.array([design.geometry[k].bounds.mean(axis=0)[[0,2]] for k in keys])
    markers = np.stack((CHECK, ORIGIN+[.62*RADIUS,0.]))
    coefficients = fit(markers, alternate(markers))
    observed = invert(alternate(centres(visual, keys)), coefficients)
    groups = np.array([k.split("-")[1] for k in keys])
    decisions = {}
    for g in np.unique(groups):
        lo,hi = design.geometry[f"bin-{g}"].bounds
        edge = np.array([[x,hi[1],hi[2] if opposite else lo[2]] for x in (lo[0],hi[0])])
        nearest = np.array([points[np.linalg.norm(points-p,axis=1).argmin()] for p in edge])
        distances = np.linalg.norm(nearest-edge,axis=1)
        if distances.max() > .001:
            raise ValueError("Tray edge endpoint outside the 1 mm association gate")
        measured = invert(alternate(nearest[:,[0,2]]),coefficients)
        decision = selector(nominal[groups==g],observed[groups==g],edge[:,[0,2]],measured)
        decisions[str(g)] = dict(**decision, association_um=(distances*1e6).tolist())
    return decisions


def study(visual, *, candidate=False):
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    decisions = {k:select(source, raw) for k,raw in (("source",source),("visual",visual))}
    reference = evaluate(visual, candidate=candidate)
    metadata = {k:reference[k] for k in ("source_sha256","visual_sha256","collision_sha256","matches_web_400","diameter_mm")}
    return dict(schema="daedalus.workcell_edge_rule.v1", **metadata, decisions=decisions,
                cases=score(reference,decisions), scope="Use the top surface edge at minimum Z. "
                "Nearest visual vertices within 1 mm of nominal corners. Select by smallest rotation "
                "disagreement before collision scoring. Exact ties use 0-8 over 2-6.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
