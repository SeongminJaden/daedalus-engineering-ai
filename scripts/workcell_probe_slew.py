"""Evaluate continuous rate-limited lift commands on registered WEB 400 geometry."""
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_probe_omission as scan

PARENT = "33a6436ede43691e68fc63a2ffba1d3fe098fc13b153c628a2204afb07264d24"


def trace(nodes, targets, rate):
    if rate <= 0 or not np.all(np.diff(nodes) > 0):
        raise ValueError("Expected positive rate and increasing X")
    y = targets[0]
    points = [[nodes[0], y]]
    for x, end, target in zip(nodes[:-1], nodes[1:], targets[:-1], strict=True):
        arrival = x + abs(target-y)*500/rate
        if arrival <= end:
            if x < arrival < end:
                points.append([arrival, target])
            y = target
        else:
            y += np.sign(target-y)*rate*(end-x)/500
        points.append([end, y])
    return np.array(points)


def clearance(edge, vertices, path, error):
    centers = np.column_stack((path[:,0],783.6+path[:,1],np.full(len(path),85)))
    lower = min(edge(a,b) for a,b in zip(centers,centers[1:]))
    result = dict(lower_mm=lower, status="clear" if lower>0 else "unresolved")
    if lower <= 0:
        for a,b in zip(centers,centers[1:]):
            d = b-a
            t = np.clip((vertices-a)@d/(d@d),0,1)
            c = a+t[:,None]*d
            shift = np.clip(vertices-c,-error,error)
            gap = np.linalg.norm(vertices-c-shift,axis=1)-scan.RADIUS
            i = int(gap.argmin())
            if gap[i] < 0:
                result.update(status="possible_contact", center_mm=c[i].tolist(),
                              shift_mm=shift[i].tolist(), vertex_mm=vertices[i].tolist(),
                              upper_mm=float(gap[i]))
                break
    return result


def study(export):
    prior = scan.archive("workcell-web-400-probe-hold.json", PARENT)
    sweep,error = scan.inputs()
    cases,paths = [],[]
    for c,p in zip(prior["cases"],(scan.QUINTIC,scan.SEPTIC),strict=True):
        length = c["ramp_mm"]
        for tick in (None,max(c["runs"],key=lambda r:r["sup_mm"])["omitted_tick"]):
            nodes = scan.NODES if tick is None else np.delete(scan.NODES,tick)
            targets = scan.profile(nodes,length,p)
            for rate in (1,2,4,8,16):
                path = trace(nodes,targets,rate)
                paths.append(path)
                cases.append(dict(ramp_mm=length,omitted_tick=tick,rate_mm_s=rate,
                                  lift_at_540_mm=float(np.interp(540,*path.T)),geometry={}))
    for key,mesh in (("source",scan.ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = scan.scene(mesh,sweep["sha256"][key])*1000
        tri = tri[((tri.max(1) >= [25,783.6,85]-error-20) &
                   (tri.min(1) <= [1125,783.85,85]+error+20)).all(1)]
        edge = scan.make_edge(tri,error)
        vertices = np.unique(tri.reshape(-1,3),axis=0)
        for case,path in zip(cases,paths,strict=True):
            case["geometry"][key] = clearance(edge,vertices,path,error)
    return dict(schema="daedalus.probe_slew.v1",parent_sha256=PARENT,sha256=sweep["sha256"],
                xyz_error_mm=error.tolist(),cases=cases,
                scope="Aligned X at 500 mm/s, Y follows the latest 48 Hz target at bounded rate. "
                "Instantaneous velocity changes. A negative vertex witness uses one admissible "
                "constant registration offset. No hardware observations.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
