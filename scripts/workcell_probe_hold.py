"""Compare causal Y sample-and-hold to the buffered WEB 400 scan."""
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_probe_omission as scan

PARENT = "59c9f40e5ab49ca40b6215e591d8187d50fedc743e8044e7b31f497eb2a1bea4"


def held(edge, a, b):
    corner = np.array([b[0], a[1], a[2]])
    return min(edge(a, corner), edge(corner, b))


def peak(nodes, length, p):
    # No edge spans both ramps, so the supremum occurs just before an update.
    if np.max(np.diff(nodes)) >= 70:
        raise ValueError("Edge may span both ramps")
    changes = abs(np.diff(scan.profile(nodes, length, p)))
    i = int(np.argmax(changes))
    return dict(sup_mm=changes[i], before_x_mm=nodes[i+1])


def study(export):
    prior = scan.archive("workcell-web-400-probe-omission.json", PARENT)
    sweep, error = scan.inputs()
    if prior["sha256"] != sweep["sha256"] or error.tolist() != prior["xyz_error_mm"]:
        raise ValueError("Changed scene or registration")
    nodes = scan.NODES
    cases = []
    for ref, p in zip(prior["cases"], (scan.QUINTIC, scan.SEPTIC), strict=True):
        length = ref["ramp_mm"]
        rows = [dict(omitted_tick=None, **peak(nodes,length,p), lower_mm={})]
        for i, r in enumerate(ref["omissions"],1):
            if r["omitted_tick"] != i:
                raise ValueError("Mismatched waypoint")
            rows.append(dict(omitted_tick=i, **peak(np.delete(nodes,i),length,p),
                             buffered_peak_mm=r["peak_mm"], lower_mm={}))
        cases.append(dict(ramp_mm=length, runs=rows))
    for key,path in (("source",scan.ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = scan.scene(path,sweep["sha256"][key])*1000
        for case,p in zip(cases,(scan.QUINTIC,scan.SEPTIC)):
            y = 783.6+scan.profile(nodes,case["ramp_mm"],p)
            points = np.column_stack((nodes,y,np.full_like(nodes,85)))
            adjacent, bridges = scan.edge_bounds(tri,error,points,held)
            gaps = [min(adjacent), *scan.omitted_bounds(adjacent,bridges)]
            for row,gap in zip(case["runs"],gaps,strict=True):
                row["lower_mm"][key] = gap
    return dict(schema="daedalus.probe_hold.v1",parent_sha256=PARENT, cases=cases,
                scope="Aligned 48 Hz, X advances at 500 mm/s. Y holds until next received command. "
                "Include vertical jump envelopes. No tracking dynamics. Nonpositive bounds are unresolved.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
