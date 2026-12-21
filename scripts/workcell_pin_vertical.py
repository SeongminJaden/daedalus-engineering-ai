"""Compare raw and deck-referenced sparse pin inspection with a common height bias."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts import workcell_pin_refinement as adaptive
from scripts.measure_roller_visibility import first_hits

prior = adaptive.prior
PARENT = "010b2b8042997e32a258e29dd31339307c2c4732e4b17da15b0bf2b68f462048"
XZ = np.array(list(product((-.05,1.21),(-.30,-.10))))


def reference(path,digest,points=XZ):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Incorrect scene")
    parts = []
    for mesh in trimesh.load_scene(path,process=False).dump():
        bounds = mesh.bounds[:,[0,2]]
        if ((points>=bounds[0]) & (points<=bounds[1])).all(axis=1).any():
            parts.append((mesh.metadata["name"],mesh))
    depth,owner = first_hits(parts,1,1,*points.T)
    if not np.all(owner=="bench") or not np.isfinite(depth).all():
        raise ValueError("Unverified deck")
    return depth*1000


def prepare(images,truth,threshold):
    low,high = [adaptive.margins(images,threshold,s) for s in (4,2)]
    target = np.stack([np.ones_like(truth),np.zeros_like(truth),truth])
    indices = np.array([(8-dz+r,8+dx+c,8-dz+r%2,8+dx+c%2)
                        for dx,dz in product(range(-7,8),repeat=2)
                        for r,c in product(range(4),repeat=2)])
    a,b,i,j = indices.T
    samples = np.array([[images[:,:,r:r+16:4,c:c+32:4]*1000
                         for c in range(20)] for r in range(20)])
    def measure(bias):
        crown = np.any(np.abs(samples+bias[:,None,None,None]-780)<=10,axis=(-2,-1))
        decision,refine = adaptive.choose(low[a,b],high[i,j],1.,crown[a,b])
        wrong = decision!=target
        return dict(failed_layouts=int(wrong.any(axis=(1,2)).sum()),
                    errors=wrong.sum(axis=(0,2)).tolist(),extra_sites=refine.sum(axis=(0,2)).tolist())
    return measure


def score(images,truth,threshold,reference_mm):
    measure = prepare(images,truth,threshold)
    rows = []
    for bias in range(-15,16):
        correction = np.median(reference_mm+bias,axis=1)-740
        rows.append(dict(bias_mm=bias,raw=measure(np.full(3,bias)),registered=measure(bias-correction)))
    return rows


def study(directory):
    raw = (prior.ROOT/"workcell-pin-refinement-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT or json.loads(raw)!=adaptive.study():
        raise ValueError("Changed adaptive baseline")
    threshold = json.loads((prior.ROOT/"workcell-pin-stride-v1.json").read_bytes())["threshold_mm"]
    labels = [json.loads(r) for r in (prior.ROOT/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()]
    truth = np.array([r["retained_at_three_sections"] for r in labels])
    src = reference(directory/"workcell.glb",labels[0]["source_sha256"])
    out = reference(directory/"workcell_glb.low.glb",labels[0]["export_sha256"])
    with np.load(prior.ROOT/"workcell-web-400-pin-rasters.npz",allow_pickle=False) as data:
        images = np.stack([data[k] for k in ("source_y_m","removed_y_m","export_y_m")])
    return dict(schema="daedalus.pin_vertical.v1",parent_sha256=PARENT,reference_xz_m=XZ.tolist(),
                source_mm=src.tolist(),export_mm=out.tolist(),layouts=3600,
                cases=score(images,truth,threshold,np.stack([src,src,out])),
                scope="Uniform vertical translation. Relief is translation invariant. Register crown "
                "heights with four independent overhead deck rays per scene, shared across sites. "
                "Source removal leaves deck rays unchanged. Arrays ordered source, removal, export. "
                "Integer pixel offsets through ±3.5 mm in X and Z. No tilt or independent pixel noise.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
