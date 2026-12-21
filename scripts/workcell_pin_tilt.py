"""Compare three-point plane and median deck calibration with a fourth check ray."""
from hashlib import sha256
from itertools import product
import json

import numpy as np

from scripts import workcell_pin_vertical as vertical

prior = vertical.prior
PARENT = "3869b093f38d08581aa4a8f4d3e891c584715b4ca3d34d95241eaae1875b670d"


def design(xz):
    return np.concatenate([xz,np.ones((*xz.shape[:-1],1))],axis=-1)


def calibrate(heights):
    # The final corner is reserved for validation.
    if heights.shape!=(3,4) or not np.isfinite(heights).all():
        raise ValueError("Expected four finite deck observations per asset")
    refs = design(vertical.XZ)
    plane = np.linalg.solve(refs[:3],(heights[:,:3]-740).T).T
    median = np.zeros_like(plane)
    median[:,2] = np.median(heights[:,:3],axis=1)-740
    return {"median":median,"plane":plane}


def inputs():
    raw = (prior.ROOT/"workcell-pin-vertical-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Changed deck reference")
    parent = json.loads(raw)
    if parent["reference_xz_m"]!=vertical.XZ.tolist():
        raise ValueError("Different reference coordinates")
    controls = prior.study()
    rows = [json.loads(r) for r in (prior.ROOT/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    truth = np.array([r["retained_at_three_sections"] for r in rows])
    centers = np.array([r["target_world_m"] for r in rows])[:,[0,2]]
    with np.load(prior.ROOT/"workcell-web-400-pin-rasters.npz",allow_pickle=False) as data:
        images = np.stack([data[k] for k in ("source_y_m","removed_y_m","export_y_m")])
        x,z = np.meshgrid(np.arange(48)-23.5,15.5-np.arange(32))
        pixels = design(centers[:,None,None,:]+np.stack([x,z],axis=-1)*float(data["pitch_m"]))
    refs = np.array([parent["source_mm"],parent["source_mm"],parent["export_mm"]])
    return refs,images,pixels,truth,controls["threshold_mm"]


def study():
    refs,images,pixels,truth,threshold = inputs()
    cases = []
    for sx,sz in product((-20.,0.,20.),repeat=2):
        bias = np.array([sx,sz,5.])
        measured = refs+design(vertical.XZ)@bias
        row = dict(slope_mm_per_m=[sx,sz])
        for mode,fit in calibrate(measured).items():
            corrected = images+np.einsum("ijkd,ad->aijk",pixels,bias-fit)/1000
            check = measured[:,3]-740-fit@design(vertical.XZ)[3]
            row[mode] = dict(check_mm=check.tolist(),**vertical.prepare(corrected,truth,threshold)(np.zeros(3)))
        cases.append(row)
    return dict(schema="daedalus.pin_tilt.v1",parent_sha256=PARENT,cases=cases,
                scope="Add 5 mm plus affine height error in absolute world X and Z at every ray. "
                "Three deck rays for both estimates, fourth held out. Same 3600 layouts. "
                "Source, removal, export order. No camera rotation, pixel displacement or noise.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
