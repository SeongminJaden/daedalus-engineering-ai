"""Bound placement recovery from overhead coordinates with and without a mesh key."""
import json

import numpy as np

from scripts.workcell_cable_dwell import archive
from scripts.workcell_instance_labels import sites

PARENT = "a890ffd5c8d4dbd6a6f8c116f86fa5eb8a0f09e0160a184947bdf296ab651ad3"


def margins(xz, keys):
    delta = xz[None,:,:]-xz[:,None,:]
    same = np.equal.outer(keys,keys)
    np.fill_diagonal(same,False)
    norm = np.abs(delta).sum(axis=2)
    # The adverse corner maximizes the projection onto the pairwise normal.
    limit = np.full(norm.shape,np.inf)
    np.divide((delta**2).sum(axis=2),2*norm,out=limit,where=same & (norm>0))
    limit[same & (norm==0)] = 0.
    return limit.min(axis=1)


def study():
    prior = archive("workcell-instance-labels-v1.json",PARENT)
    groups = prior["cases"]["shared"]["mesh"]["groups"]
    keys = {name:g["label"] for g in groups for name in g["sites"]}
    points = list(sites())
    if len(keys)!=len(points) or sum(len(g["sites"]) for g in groups)!=len(points):
        raise ValueError("Unexpected shared placement roster")
    coords = np.array([p[1:] for p in points])*1000
    cases = {}
    for name,labels in (("coordinates",["all"]*len(points)),
                        ("coordinates_and_mesh",[keys[p[0]] for p in points])):
        limits = margins(coords,labels)
        rows = []
        for width in (128,160,192,256,320,400,401,480,640,800,914,915,960,1280):
            bound = 1+2.5*1280/width
            failed = [p[0] for p,d in zip(points,limits) if d<=bound+1e-9]
            rows.append(dict(width_px=width,error_mm=bound,guaranteed=len(points)-len(failed),
                             uncertified=failed))
        cases[name] = dict(tie_radius_mm=float(limits.min()),rows=rows)
    return dict(schema="daedalus.instance_localization.v1",parent_sha256=PARENT,
                sites=len(points),cases=cases,
                scope="Orthographic 1280 mm horizontal span, square pixels, known calibration. "
                "Each coordinate includes 1 mm patch offset, half a pixel rounding and two pixels "
                "localization error. Nearest Euclidean site, ties uncertified. Assume correct mesh "
                "key when used and visibility of every query. Synthetic coordinate bounds only.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
