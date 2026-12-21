"""Compare centerline standoff with nearest-surface ball clearance on lane 2."""
import argparse
import json
from pathlib import Path

import numpy as np
from trimesh.triangles import closest_point

from scripts.workcell_probe_correction import ROOT, RADIUS, archive, height, inputs, scene

PARENT = "f07f27df5cea2d8ae5a7fadaf6ee0576327de3d5ea8513b6f6eec5e9a80ac561"


def axial_hit(tri, center):
    """Highest point below center on a nonvertical projected triangle."""
    p = tri[:, :, [0,2]]-center[[0,2]]
    area = p[:,:,0]*np.roll(p[:,:,1],-1,axis=1)-p[:,:,1]*np.roll(p[:,:,0],-1,axis=1)
    den = area.sum(axis=1)
    valid = (abs(den)>1e-12) & ((area>=-1e-12).all(axis=1) | (area<=1e-12).all(axis=1))
    weights = np.roll(area[valid],-1,axis=1)/den[valid,None]
    y = (weights*tri[valid,:,1]).sum(axis=1)
    return float(y[y<=center[1]].max())


def profile(tri, lift):
    # Include every triangle that can come within 20 mm of either center path.
    low = np.array([510.,783.6,85.])-20
    high = np.array([640.,783.6+lift,85.])+20
    tri = tri[((tri.max(axis=1)>=low) & (tri.min(axis=1)<=high)).all(axis=1)]
    rows = []
    for x in range(510,641):
        center = np.array([x,783.6,85.])
        delta = height(x,lift)
        hit = axial_hit(tri,center)
        if hit > center[1] or center[1]+delta-hit >= 20:
            raise ValueError("Axial hit outside the retained search region")
        values = {}
        for key, dy in (("original",0.),("corrected",delta)):
            c = center+[0,dy,0]
            points = closest_point(tri,np.broadcast_to(c,(len(tri),3)))
            distances = np.linalg.norm(points-c,axis=1)
            i = distances.argmin()
            if not np.isfinite(distances[i]) or distances[i]>=20:
                raise ValueError("Nearest point not certified")
            values[key] = dict(axial_mm=float(c[1]-RADIUS-hit),
                               gap_mm=float(distances[i]-RADIUS), point_mm=points[i].tolist())
        rows.append(dict(x_mm=x, lift_mm=delta, **values))
    return rows


def study(export):
    prior = archive("workcell-web-400-probe-correction.json",PARENT)
    sweep,_ = inputs()
    cases = {k:profile(scene(path,sweep["sha256"][k])*1000,prior["lift_mm"])
             for k,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export))}
    return dict(schema="daedalus.probe_standoff.v1",parent_sha256=PARENT,cases=cases,
                scope="Nominal geometry at 1 mm stations, no registration offsets. Vertical "
                "first hits exclude edge-on faces. Negative sphere gaps indicate intersection. "
                "No sensor response or independent test scene.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
