"""Estimate registration from partially visible outer rims on archived WEB 400."""
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_bore_registration as registration

PARENT = "12f2e73d8800c9bd1c1b21901e941f5d5b5f69377fe6a8b44e77df0477cd7235"
offset = registration.offset
ANGLES = np.arange(64)*2*np.pi/64
UNIT = np.column_stack((np.cos(ANGLES),np.sin(ANGLES)))
RADII = np.arange(17500.,20501.,25.)


def fit(points):
    points = np.asarray(points)
    if points.ndim!=2 or points.shape[1]!=2 or len(points)<3 or not np.isfinite(points).all():
        raise ValueError("Incomplete rim")
    matrix = np.column_stack((2*points,np.ones(len(points))))
    solution,_,rank,_ = np.linalg.lstsq(matrix,(points**2).sum(axis=1),rcond=None)
    if rank!=3:
        raise ValueError("Degenerate rim")
    return solution[:2]


def observe(mesh,box,shift):
    center = box.mean(axis=0)[[0,2]]
    pixels = UNIT[:,None,:]*RADII[None,:,None]
    rays = center+(pixels-shift)*1e-6
    depth,_ = offset.phase.first_hits([("rim",mesh)],1,1,rays[:,:,0],rays[:,:,1])
    mask = depth>=box[1,1]-.002
    if not mask[:,0].all() or mask[:,-1].any():
        raise ValueError(("Unbracketed upper rim",mesh.metadata["name"],mask[:,0].sum(),mask[:,-1].sum(), mask.sum(axis=1).min()))
    outer = len(RADII)-1-np.argmax(mask[:,::-1],axis=1)
    return UNIT*(RADII[outer]+12.5)[:,None]


def study(export):
    prior = offset.phase.prior
    load = prior.pixels.archive
    baseline = load("workcell-bore-registration-v1.json",PARENT)
    anchor = load("workcell-bore-offset-v1.json",baseline["parent_sha256"])
    parent = load("workcell-bore-phase-v1.json",anchor["parent_sha256"])
    sampling = load("workcell-bore-sampling-v1.json",parent["parent_sha256"])
    pin = load("workcell-pin-visibility-400.json",sampling["pin_sha256"])
    names = sorted(sampling["cases"])
    boxes,meshes = registration.geometry(export,pin,names)
    shift = np.array(baseline["shift_um"])
    points = {n:observe(meshes[n],boxes[n],shift) for n in names}
    cases = {}
    for label,keep in (("full",np.ones(64,bool)),("hide_positive_x",UNIT[:,0]<.5),("hide_negative_x",UNIT[:,0]>-.5)):
        observed = {n:fit(p[keep]) for n,p in points.items()}
        rows = {}
        for name in names:
            delta = registration.estimate(observed,name)
            axis = boxes[name].mean(axis=0)[[0,2]]+(shift-delta)*1e-6
            result = offset.assess(meshes[name],axis,pin["pin_diameter_mm"]/2000,
                                   boxes[name][1,1],sampling["cases"][name]["contact"]["depth_mm"],
                                   sampling["target_mm"])
            rows[name] = dict(observed_um=observed[name].tolist(),estimated_um=delta.tolist(),**result)
        cases[label] = dict(spokes=int(keep.sum()),sites=rows)
    return dict(schema="daedalus.bore_occlusion.v1",parent_sha256=PARENT,shift_um=shift.tolist(),
                cases=cases,scope="Isolated upper surface first hits within 2 mm of source top. "
                "64 radial lines from 17.5 to 20.5 mm at 25 um pitch. Masks exclude cos(theta)>=0.5 or <=-0.5 "
                "from registration only. Algebraic circle fits, leave-one-out median. Known identities.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
