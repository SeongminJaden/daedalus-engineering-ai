"""Refine flagged strips by counting subrays within the projected split triangle."""
import json

import numpy as np

from scripts.replay_seam_bundle import samples
from scripts.seam_precision_screen import (ROOT, SPLITS, PIN, NODE, checked, controls_for_edges,
                                           projected_edge, screen)

QUARTERS = "2c798e4ec7fc7f26f6ba644216b323d56924610b0485c50b90895929d9273109"


def occupancy(points, rays):
    """Include boundary rays, allowing either winding and a collinear edge."""
    inside = np.ones(rays.shape[:-1], dtype=bool)
    reverse = inside.copy()
    for a,b in zip(points, np.roll(points,-1,axis=0), strict=True):
        dx, dz = b-a
        cross = dx*(rays[...,1]-a[1])-dz*(rays[...,0]-a[0])
        inside &= cross >= -1e-18
        reverse &= cross <= 1e-18
    box = ((rays >= points.min(axis=0)) & (rays <= points.max(axis=0))).all(axis=-1)
    return float(((inside | reverse) & box).mean(axis=-1).max())


def study():
    prior = json.loads(checked(ROOT / "workcell-seam-split-edges-v1.json", SPLITS))
    quarters = json.loads(checked(ROOT / "workcell-seam-quarter-splits-v1.json", QUARTERS))
    nodes = json.loads(checked(ROOT / "workcell-seam-node-transfer-v1.json", NODE))
    spec = json.loads(checked(ROOT / "workcell-seam-diagnostics-v1.json", PIN))
    views = {v["view_id"]:v for v in spec["views"]}
    matrices = {tuple(np.array(c["matrix"])[:3,3]):np.array(c["matrix"]) for c in nodes["cases"]}
    edges = {face:mesh.triangles[0,:2] for _,face,mesh,_,_ in controls_for_edges()}
    threshold = spec["minimum_change"]
    cases = []
    for case in [dict(fraction=.5, **prior["cases"][0]), *quarters["cases"]]:
        rows = []
        for r in case["results"]:
            view = views[r["view"]]
            points = np.array(projected_edge(view,r,edges,matrices,case["fraction"]))
            first = screen(*points,spec["pixel_pitch_m"],spec["subrays_per_side"],threshold)
            peak = occupancy(points,samples(spec,view)) if first["flag"] else None
            rows.append(dict(view=r["view"], translation_m=r["translation_m"], mode=r["mode"],
                             strip_flag=first["flag"], triangle_peak=peak, flag=peak is not None and peak>=threshold,
                             observed=r["status"], measured_peak=r["peak"]))
        valid = [r for r in rows if r["observed"]!="invalid_depth"]
        cases.append(dict(fraction=case["fraction"], depth_valid=len(valid),
                          strip_flags=sum(r["strip_flag"] for r in valid),
                          refined_flags=sum(r["flag"] for r in valid),
                          extra=sum(r["flag"] and r["observed"]!="zero_alarm" for r in valid),
                          missed=sum(not r["flag"] and r["observed"]=="zero_alarm" for r in valid),
                          results=rows))
    return dict(schema="daedalus.seam_footprint_screen.v1", splits_sha256=SPLITS, quarters_sha256=QUARTERS,
                manifest_sha256=PIN,node_sha256=NODE,cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
