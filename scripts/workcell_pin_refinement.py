"""Evaluate measured relief as a trigger for nested roller pin reinspection."""
from hashlib import sha256
from itertools import product
import json

import numpy as np

from scripts import workcell_pin_registration as previous

prior = previous.prior
PARENT = "cde32c04004652c4ab430b5fdfc1ae4c4b7b9783d262d35fa0fbd963099bf358"


def margins(images,threshold,stride):
    return np.array([[prior.relief_mm(images[:,:,r:r+16:stride,c:c+32:stride])-threshold
                      for c in range(16+stride)] for r in range(16+stride)])


def choose(coarse,fine,band,crown=None):
    if band<0 or not np.isfinite(band):
        raise ValueError("Invalid refinement band")
    refine = np.abs(coarse)<=band
    if crown is not None:
        refine |= (coarse>0)!=crown
    return np.where(refine,fine,coarse)>0,refine


def study():
    raw = (prior.ROOT/"workcell-pin-registration-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT or json.loads(raw)!=previous.study():
        raise ValueError("Registration control changed")
    threshold = json.loads((prior.ROOT/"workcell-pin-stride-v1.json").read_bytes())["threshold_mm"]
    labels = [json.loads(r) for r in (prior.ROOT/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    truth = np.array([r["retained_at_three_sections"] for r in labels])
    target = np.stack([np.ones_like(truth),np.zeros_like(truth),truth])
    with np.load(prior.ROOT/"workcell-web-400-pin-rasters.npz",allow_pickle=False) as data:
        images = np.stack([data[k] for k in ("source_y_m","removed_y_m","export_y_m")])
    coarse,fine = [margins(images,threshold,s) for s in (4,2)]
    # Axle center is at 780 mm and nominal radius is 6 mm.
    crown = np.array([[np.any(np.abs(images[:,:,r:r+16:4,c:c+32:4]-.780)<=.010,axis=(-2,-1))
                       for c in range(20)] for r in range(20)])
    cases = []
    for radius in range(9):
        indices = np.array([(8-dz+r,8+dx+c,8-dz+r%2,8+dx+c%2)
                            for dx,dz in product(range(-radius,radius+1),repeat=2)
                            if max(abs(dx),abs(dz))==radius
                            for r,c in product(range(4),repeat=2)])
        a,b,i,j = indices.T
        low,high = coarse[a,b],fine[i,j]
        for band,guard in ((1.,False),(5.,False),(10.,False),(1.,True)):
            prediction,refine = choose(low,high,band,crown[a,b] if guard else None)
            wrong = prediction!=target
            missed = wrong & ~refine
            witness = None
            if missed.any():
                k,asset,site = np.unravel_index(np.where(missed,abs(low),-1).argmax(),low.shape)
                witness = dict(site=labels[site]["site"],asset=("source","removed","export")[asset],
                               starts=indices[k].tolist(),sparse_margin_mm=float(low[k,asset,site]),
                               dense_margin_mm=float(high[k,asset,site]))
            cases.append(dict(radius_px=radius,crown_check=guard,band_mm=band,layouts=len(a),
                              joint_failures=int(wrong.any(axis=(1,2)).sum()),
                              errors_by_asset=wrong.sum(axis=(0,2)).tolist(),
                              dense_failures=int(((high>0)!=target).any(axis=(1,2)).sum()),
                              refinements=refine.sum(axis=(0,2)).tolist(),
                              missed_trigger=witness))
    return dict(schema="daedalus.pin_refinement.v1",parent_sha256=PARENT,cases=cases,
                scope="32 sparse rays, 96 additional rays for sites within the absolute relief band. "
                "Optional disagreement check uses any sparse hit in 770 to 790 mm. Counts ordered source, removal, export. Dense margins precomputed for offline scoring "
                "only. Shift-phase pairs can reuse identical samples. Same-scene diagnostic.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
