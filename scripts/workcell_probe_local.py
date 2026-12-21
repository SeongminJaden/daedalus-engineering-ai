"""Bound exact point-to-mesh queries with a retained route box and a seed face."""
import argparse
import json
from pathlib import Path

import numpy as np
from trimesh.triangles import closest_point

from scripts.workcell_probe_rays import ROOT, RADIUS, archive, inputs, scene
from scripts.workcell_probe_rays import PARENT as PROFILE

PARENT = "1e5680e234f63d6974cfa4698fea8ea4066121949078943489c2dbb5557f8443"


def nearest(tri, low, high, center, *, envelope=20):
    delta = np.maximum(0.,np.maximum(low-center,center-high))
    bound = np.linalg.norm(delta,axis=1)
    i = bound.argmin()
    seed = closest_point(tri[i:i+1],center[None,:])[0]
    upper = np.linalg.norm(seed-center)
    keep = np.flatnonzero(bound<=upper+1e-9)
    if not len(keep):
        raise ValueError("No finite seed")
    points = closest_point(tri[keep],np.broadcast_to(center,(len(keep),3)))
    distances = np.linalg.norm(points-center,axis=1)
    best = distances.min()
    if not np.isfinite(best) or best>=envelope:
        raise ValueError("Route envelope cannot certify result")
    return float(best-RADIUS),len(keep)


def compare(tri, rows, controls):
    low,high = tri.min(axis=1),tri.max(axis=1)
    mask = ((low<=[660,803.85,105]) & (high>=[490,763.6,65])).all(axis=1)
    local = tri[mask]
    lo,hi = low[mask],high[mask]
    results = {}
    for path in ("original","corrected","offset"):
        if path=="offset":
            queries = [(569,s["lift_um"]/1000,s["gap_um"]/1000) for s in controls]
        else:
            queries = [(r["x_mm"],0 if path=="original" else r["lift_mm"],r[path]["gap_mm"])
                       for r in rows]
        errors,counts,hits = [],[],[]
        for i,(x,lift,expected) in enumerate(queries):
            if not (510<=x<=640 and 0<=lift<=.25):
                raise ValueError("Center outside certified route")
            gap,count = nearest(local,lo,hi,np.array([x,783.6+lift,85.]))
            if abs(gap-expected)>1e-9 or (gap<=0)!=(expected<=0):
                raise ValueError("Contact reference mismatch")
            errors.append(abs(gap-expected))
            counts.append(count)
            if gap<=0:
                hits.append(i)
        results[path] = dict(candidate_counts=counts,hit_indices=hits,max_error_mm=max(errors),
                             triangle_evaluations=sum(counts)+len(counts))
    return dict(mesh_faces=len(tri),route_faces=len(local),results=results)


def study(export):
    profile = archive("workcell-web-400-probe-standoff.json",PROFILE)
    offset = archive("workcell-web-400-probe-offset.json",PARENT)
    sweep,_ = inputs()
    cases = {}
    for key,path in (("source",ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = scene(path,sweep["sha256"][key])*1000
        cases[key] = compare(tri,profile["cases"][key],offset["cases"][key])
    return dict(schema="daedalus.probe_local.v1",profile_sha256=PROFILE,parent_sha256=PARENT,
                cases=cases,scope="Zero-based indices into each parent profile. Counts include "
                "one extra seed evaluation per query in triangle_evaluations. Box tests excluded.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
