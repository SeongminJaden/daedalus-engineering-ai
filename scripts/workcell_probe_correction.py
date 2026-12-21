"""Local quintic lift over the job 400 cable crown with fixed path endpoints."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_route import ROOT, RADIUS, LIFT, archive, inputs, lower_gap, scene

PARENT = "bc357633280f4edede5ef83b82bfccdcd878e09defb66b1c0e5cf628596167ac"
BREAKS = [25, 510, 540, 610, 640, 1125]


def height(x, lift):
    t = np.clip(min((x-510)/30, (640-x)/30), 0., 1.)
    return float(lift*t**3*(10-15*t+6*t*t))


def study(export):
    prior = archive("workcell-web-400-probe-route.json", PARENT)
    sweep, error = inputs()
    cases = {}
    for key, path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        tri = scene(path, sweep["sha256"][key])*1000
        route = prior["cases"][key]
        leg, = [r for r in route["legs"] if r["phase"] == "scan" and r["lane"] == 2]
        if leg["start_mm"] != [25,783.6,85] or leg["end_mm"] != [1125,783.6,85]:
            raise ValueError("Changed lane endpoints")
        unchanged = [r["ball"]["lower_mm"] for r in route["legs"] if r != leg]
        if len(unchanged) != 30 or min(unchanged) <= 0 or min(route["support_lower"].values()) <= 0:
            raise ValueError("Original transitions or supports lack clearance")
        bounds = []
        for x0,x1 in zip(BREAKS, BREAKS[1:]):
            # The quintic is monotone on each piece, so endpoints enclose the curve.
            y0,y1 = sorted(height(x,.25) for x in (x0,x1))
            if not 0 <= y0 <= y1 <= LIFT:
                raise ValueError("Outside the support envelope")
            gap = lower_gap(tri, np.array([x0,783.6+y0,85])-error, np.array([x1,783.6+y1,85])+error)
            bounds.append(gap)
        cases[key] = dict(original=leg["ball"], piece_lower_mm=bounds,
                          unchanged_lower_mm=min(unchanged), support_lower=route["support_lower"])
    point = np.array(cases["export"]["original"]["vertex_mm"])
    offset = np.array([0., -error[1], point[2]-85])
    if np.any(abs(offset) > error) or not 540 <= point[0] <= 610:
        raise ValueError("Crown witness outside control envelope")
    threshold = float(point[1]+RADIUS-(783.6+offset[1]))
    return dict(schema="daedalus.probe_correction.v1", parent_sha256=PARENT, cases=cases,
                breakpoints_mm=BREAKS, lift_mm=.25, contact_offset_mm=offset.tolist(),
                crown_touch_lift_mm=threshold, scope="Retrospective lane 2 correction on WEB 400. "
                "Fixed XZ path and nominal speed along X. No force or inspection quality model.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
