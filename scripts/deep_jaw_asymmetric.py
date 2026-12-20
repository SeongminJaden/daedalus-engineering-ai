"""Replan opposing jaw paths under independent axial and lateral placement errors."""
import json

import numpy as np
from scipy.optimize import linprog

from scripts import deep_jaw_clearance as clearance

PARENT = "eff020823dfc31e84ffbb4b1b641d5106426dcd791e04f1d1010b18e7ef12c3b"


def plan(boxes, probe, length, slope):
    """Maximize equal X and Z error half-widths, solving in micrometres."""
    (left,a,z0,z1),(b,width,z2,z3) = boxes
    if not (left == 0 and 0 < b <= a < width and 0 < probe < width and slope > 0
            and length > 0 and -.003 < z0-length/2 and z0 < z1 < z2 < z3 and z3+length/2 < .003):
        raise ValueError("Expected two ordered, opposed gate rectangles")
    # Variables are the two constant left-edge positions and the square radius.
    # For radius r the axial ramp must start r later and finish r earlier.
    A = [[-1,0,1],[1,0,1],[0,-1,1],[0,1,1],[1,-1,2*slope]]
    limits = [-a,width-probe,0,b-probe,slope*(z2-z1-length)]
    solution = linprog([0,0,-1],A_ub=A,b_ub=np.array(limits)*1e6,method="highs")
    if solution.status == 2:
        return None
    if not solution.success:
        raise ValueError(solution.message)
    radius = solution.x[2]*1e-6
    if radius <= 0:
        return None
    # Contact at the supremum is excluded. Construct a witness at 99% with slack.
    r = radius*.99
    x,y = a+.995*radius,b-probe-.995*radius
    p,q = z1+length/2+r,z2-length/2-r
    path = [[-.003,x],[p,x],[q,y],[.003,y]]
    # Independent collision check over the entire path using the swept rectangle.
    expanded = [[z,t-r] for z,t in path]
    if not clearance.verify(expanded,boxes,width,probe+2*r,length+2*r,slope):
        raise ValueError("Expanded probe touches a gate or exceeds slope")
    return dict(square_supremum_nm=radius*1e9,verified_half_width_nm=r*1e9,path_zx_m=path)


def study():
    checked = clearance.compare.model.checked
    root = clearance.compare.ROOT
    best = json.loads(checked(root/"workcell-deep-jaw-optimal-v1.json",PARENT))
    controls = json.loads(checked(root/"workcell-deep-jaw-clearance-v1.json",best["parent_sha256"]))
    slopes = json.loads(checked(root/"workcell-deep-jaw-slope-v1.json",controls["parent_sha256"]))
    routes = json.loads(checked(root/"workcell-deep-jaw-route-v1.json",slopes["parent_sha256"]))
    rows = []
    for old in best["results"]:
        source, = [c for c in routes["results"] if c["sha256"] == old["mesh_sha256"]]
        archived, = [c for c in old["cases"] if c["ratio"] == 1.1]
        short, = [c for c in source["results"] if c["movable"]]
        length = short["length_mm"]/1000
        probe = source["probe_width_um"]*1e-6
        slope = archived["slope_um_per_mm"]*.001
        for a,b in ((.5,.5),(.4,.4),(.6,.6),(.6,.5)):
            boxes = [list(box) for box in source["patch_bounds_xmin_xmax_zmin_zmax_m"]]
            width = boxes[1][1]
            boxes[0][1],boxes[1][0] = a*width,b*width
            fixed = clearance.verify(archived["path_zx_m"],boxes,width,probe,length,slope)
            rows.append(dict(source_sha256=old["mesh_sha256"],width_um=old["width_um"],
                             gate_edges_fraction=[a,b],slope_um_per_mm=archived["slope_um_per_mm"],
                             original_path_clear=fixed,replanned=plan(boxes,probe,length,slope)))
    return dict(schema="daedalus.deep_jaw_asymmetric.v1",parent_sha256=PARENT,results=rows)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
