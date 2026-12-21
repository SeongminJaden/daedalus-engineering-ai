"""Test finite lateral sampling against full-sphere distances on cable 2."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_standoff import ROOT, RADIUS, archive, axial_hit, inputs, scene

PARENT = "885e4fd869ac66a9018a5c1871ab31d4bb024d346c5597b7c1211e80ad9ac595"
Z = np.arange(-32, 33)/16


def rays(tri, offsets=Z):
    low, high = tri.min(axis=1), tri.max(axis=1)
    keep = (low[:,1] <= 783.6) & (high[:,1] >= 763.6) & (low[:,2] <= 87) & (high[:,2] >= 83)
    tri = tri[keep]
    lo, hi = low[keep,0], high[keep,0]
    lines = []
    for x in range(508,643):
        candidates = tri[(lo <= x) & (hi >= x)]
        lines.append([axial_hit(candidates, np.array([x,783.6,85+z])) for z in offsets])
    return np.array(lines)


def screen(lines, rows, stride, reach, *, offsets=Z):
    dx = np.arange(-reach,reach+1)
    columns = np.flatnonzero(offsets == 0) if not stride else np.arange(0,len(offsets),stride)
    if not len(columns):
        raise ValueError("Grid lacks the requested center ray")
    dz = offsets[columns]
    sag = RADIUS-np.sqrt(RADIUS**2-dx[:,None]**2-dz**2)
    result = {}
    for path in ("original","corrected"):
        missed, detected = [], []
        for row in rows:
            x = row["x_mm"]
            footprint = lines[np.ix_(x-508+dx, columns)]
            lift = row["lift_mm"] if path == "corrected" else 0.
            clearance = 783.6+lift-RADIUS+sag-footprint
            if row[path]["gap_mm"] <= 0:
                if clearance.min() > 0:
                    missed.append(x)
                else:
                    i,j = np.unravel_index(clearance.argmin(),clearance.shape)
                    detected.append([x,int(dx[i]),float(dz[j]),float(clearance[i,j])])
            elif clearance.min() <= 0:
                raise ValueError("Ray hit contradicts full sphere clearance")
        result[path] = dict(missed_x_mm=missed, hits_x_dx_dz_vertical_gap_mm=detected)
    return dict(rays_per_row=len(columns), x_reach_mm=reach,
                pitch_mm=float(dz[1]-dz[0]) if len(dz)>1 else None, **result)


def study(export):
    prior = archive("workcell-web-400-probe-standoff.json", PARENT)
    sweep,_ = inputs()
    cases = {}
    for key,path in (("source", ROOT/"complex-workcell-001.glb"), ("export", export)):
        rows = prior["cases"][key]
        lines = rays(scene(path,sweep["sha256"][key])*1000)
        if not np.allclose(770.1-lines[2:-2,32], [r["original"]["axial_mm"] for r in rows],
                           rtol=0, atol=1e-9):
            raise ValueError("Center ray differs from baseline")
        cases[key] = [screen(lines,rows,stride,reach) for reach in (0,2)
                      for stride in (0,16,8,4,2,1)]
    return dict(schema="daedalus.probe_rays.v1",parent_sha256=PARENT,cases=cases,
                scope="Nominal downward rays, lateral half-width 2 mm, optional adjacent rows "
                "at 1 mm pitch. Each hit witnesses sphere intersection. Misses cannot prove clearance.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
