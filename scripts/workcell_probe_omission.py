"""Drop one interior waypoint from a buffered, piecewise linear probe scan."""
import json
from pathlib import Path
import sys

import numpy as np

from scripts.workcell_probe_interpolation import QUINTIC, SEPTIC, profile, maximum_nodes
from scripts.workcell_probe_route import ROOT, archive, inputs, scene, lower_gap, RADIUS

PARENT = "e11a9c467e0bc7f447e5a84cdba108d810791d06bca26ba3d822359866d5ca64"
NODES = np.r_[np.arange(25., 1125., 500/48), 1125.]


def omitted_bounds(adjacent, bridges):
    return [min(adjacent[:i]+[gap]+adjacent[i+2:]) for i, gap in enumerate(bridges)]


def make_edge(tri, error):
    lo, hi = tri.min(1), tri.max(1)

    def edge(a, b):
        # Faces excluded along any axis are at least 20 mm from the center.
        low, high = np.minimum(a,b)-error, np.maximum(a,b)+error
        local = tri[((hi >= low-20) & (lo <= high+20)).all(1)]
        cap = 20-RADIUS
        if not len(local):
            return cap
        gap = lower_gap(local, low, high)
        if gap > 0:
            return min(cap, gap)
        parts = np.linspace(a,b,17)
        return min(cap, min(lower_gap(local, np.minimum(u,v)-error, np.maximum(u,v)+error)
                            for u,v in zip(parts,parts[1:])))

    return edge


def edge_bounds(tri, error, points, segment):
    edge = make_edge(tri,error)
    return [[segment(edge,a,b) for a,b in zip(points, points[j:])] for j in (1,2)]


def bounds(tri, error, points):
    adjacent, bridges = edge_bounds(tri,error,points,lambda edge,a,b: edge(a,b))
    return omitted_bounds(adjacent, bridges)


def study(export):
    prior = archive("workcell-web-400-probe-interpolation.json", PARENT)
    sweep, error = inputs()
    cases = []
    for length, p in ((30, QUINTIC), (35, SEPTIC)):
        ref, = [r for r in prior["cases"] if r["speed_mm_s"] == 500 and r["hz"] == 48
                and r["ramp_mm"] == length]
        rows = []
        for i in range(1,len(NODES)-1):
            peak,x = maximum_nodes(length,p,np.delete(NODES,i))
            rows.append(dict(omitted_tick=i, peak_mm=peak, x_mm=x, lower_mm={}))
        limit = ref["any_phase_bound_mm"]
        if max(r["peak_mm"] for r in rows) > 4*limit+1e-10:
            raise ValueError("Acceleration bound exceeded")
        cases.append(dict(ramp_mm=length, any_phase_error_mm=4*limit,
                          any_phase_lower_mm={k:v-3*limit for k,v in ref["clearance_lower_mm"].items()},
                          omissions=rows))
    for key,path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        tri = scene(path,sweep["sha256"][key])*1000
        tri = tri[((tri.max(1) >= [25,783.6,85]-error-20) &
                   (tri.min(1) <= [1125,783.85,85]+error+20)).all(1)]
        for case,p in zip(cases,(QUINTIC,SEPTIC)):
            points = np.column_stack((NODES,783.6+profile(NODES,case["ramp_mm"],p),np.full_like(NODES,85)))
            for row,gap in zip(case["omissions"],bounds(tri,error,points),strict=True):
                row["lower_mm"][key] = gap
    return dict(schema="daedalus.probe_omission.v1", parent_sha256=PARENT,
                sha256=sweep["sha256"], xyz_error_mm=error.tolist(), cases=cases,
                scope="500 mm/s at 48 Hz, first waypoint X=25 mm. One missing interior waypoint, "
                "linear bridge with lookahead. Nonpositive lower bounds are inconclusive.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
