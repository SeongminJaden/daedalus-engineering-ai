"""Stress a withheld corner check with one or two biased deck observations."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_tilt as tilt

PARENT = "0ed0d03143b68aef14c090448e8e7472a665458c4a66a09970a19d0ccf6f76d5"
CENTER = np.array([[.575,-.20]])


def checks(measured,center,limit=1.):
    fit = tilt.calibrate(measured)["plane"]
    corner = measured[:,3]-740-fit@tilt.design(tilt.vertical.XZ)[3]
    middle = center-740-fit@tilt.design(CENTER)[0]
    return fit,corner,middle,bool(np.all(abs(corner)<=limit)),bool(np.all(abs(middle)<=limit))


def study(directory):
    raw = (tilt.prior.ROOT/"workcell-pin-tilt-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=PARENT:
        raise ValueError("Changed calibration archive")
    refs,images,pixels,truth,threshold = tilt.inputs()
    label = json.loads((tilt.prior.ROOT/"workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    src = tilt.vertical.reference(directory/"workcell.glb",label["source_sha256"],CENTER)[0]
    out = tilt.vertical.reference(directory/"workcell_glb.low.glb",label["export_sha256"],CENTER)[0]
    center = np.array([src,src,out])
    cases = []
    for count in (0,1,2):
        for indices in combinations(range(4),count):
            for bias in ((-10.,10.) if count else (0.,)):
                measured = refs.copy()
                measured[:,list(indices)] += bias
                fit,corner,middle,ok,independent = checks(measured,center)
                corrected = images-np.einsum("ijkd,ad->aijk",pixels,fit)/1000
                inspection = tilt.vertical.prepare(corrected,truth,threshold)(np.zeros(3))
                cases.append(dict(indices=indices,bias_mm=bias,corner_mm=corner.tolist(),center_mm=middle.tolist(),
                                  corner_accept=ok,both_accept=ok and independent,**inspection))
    return dict(schema="daedalus.pin_reference_fault.v1",parent_sha256=PARENT,center_xz_m=CENTER[0].tolist(),
                center_mm=center.tolist(),limit_mm=1.,cases=cases,
                scope="Only corner measurements perturbed. Equal signed error for paired corners. "
                "Center ray uncorrupted. All 3600 layouts scored even for rejected fits to measure "
                "counterfactual risk. Arrays ordered source, removal, export. Same archived scene.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
