"""Exact integer crop and sampling phase envelope for 48 WEB 400 roller sites."""
from hashlib import sha256
from itertools import product
import json

import numpy as np

from scripts import workcell_pin_stride as prior

PARENT = "3f10164257a5a2a6d89af4652c580e1596df99b44273095143f2c5cc5191a4a6"


def inspect(images,truth,names,threshold,stride):
    if images.shape!=(3,48,32,48) or stride not in (2,4):
        raise ValueError("Expected native images and a supported stride")
    targets = np.stack([np.ones_like(truth),np.zeros_like(truth),truth])
    records = {}
    for r,c in product(range(16+stride),repeat=2):
        patch = images[:,:,r:r+16:stride,c:c+32:stride]
        scores = prior.relief_mm(patch)
        margins = np.where(targets,scores-threshold,threshold-scores)
        i,j = np.unravel_index(margins.argmin(),margins.shape)
        wrong = (scores>threshold)!=targets
        records[r,c] = dict(start=[r,c],errors=wrong.sum(axis=1).tolist(),
                            margin_mm=float(margins[i,j]),asset=("source","removed","export")[i],
                            site=str(names[j]))
    rings = []
    for radius in range(9):
        layouts = []
        for dx,dz in product(range(-radius,radius+1),repeat=2):
            if max(abs(dx),abs(dz))!=radius:
                continue
            for row,col in product(range(stride),repeat=2):
                rec = records[8-dz+row,8+dx+col]
                layouts.append((rec,dx,dz,row,col))
        worst,dx,dz,row,col = min(layouts,key=lambda x:x[0]["margin_mm"])
        rings.append(dict(radius_px=radius,layouts=len(layouts),
                          control_failures=sum(any(r["errors"][:2]) for r,*_ in layouts),
                          export_failures=sum(r["errors"][2]>0 for r,*_ in layouts),
                          joint_passes=sum(not any(r["errors"]) for r,*_ in layouts),
                          worst=dict(dx_px=dx,dz_px=dz,row=row,col=col,**worst)))
    return dict(stride=stride,rays=512//stride**2,rings=rings,starts=list(records.values()))


def study():
    raw = (prior.ROOT/"workcell-pin-stride-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT or prior.study()!=json.loads(raw):
        raise ValueError("Changed calibration")
    parent = json.loads(raw)
    truth = np.array([json.loads(row)["retained_at_three_sections"] for row in
                      (prior.ROOT/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()])
    with np.load(prior.ROOT/"workcell-web-400-pin-rasters.npz",allow_pickle=False) as f:
        images = np.stack([f[k] for k in ("source_y_m","removed_y_m","export_y_m")])
        cases = [inspect(images,truth,f["site"],parent["threshold_mm"],s) for s in (2,4)]
    return dict(schema="daedalus.pin_registration.v1",parent_sha256=PARENT,cases=cases,
                scope="16x32 crop. Rings at max absolute X or Z shift in native pixels. "
                "All phase and shift pairs counted, including repeated ray sets. Starts list unique "
                "top-left ray coordinates. Errors in source, removed, export order. Worst signed "
                "relief margin across all 144 labels. No continuous pose or sensor noise claim.")


if __name__=="__main__":
    print(json.dumps(study(),separators=(",",":"),allow_nan=False))
