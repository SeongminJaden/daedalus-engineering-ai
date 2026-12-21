"""Propagate landmark group deletion through the optical rim measurement."""
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_bore_registration as registration

PARENT = "85a0477474426321848d5a5ecb45c7ed1b083cf21ffee5872988566baffda8fa"
offset = registration.offset
NAMES = {f"bushing-{i}-{j}" for i in range(4) for j in range(9)}


def perturbations(observations,target):
    if set(observations)!=NAMES:
        raise ValueError("Expected a complete workcell")
    base = registration.estimate(observations,target)
    shifts = []
    for group in range(4):
        others = [v for n,v in observations.items() if n!=target and not n.startswith(f"bushing-{group}-")]
        shifts.append(base-np.median(others,axis=0))
    return np.array(shifts)


def study(export):
    load = offset.phase.prior.pixels.archive
    observations = load("workcell-bore-occlusion-v1.json",PARENT)
    baseline = load("workcell-bore-registration-v1.json",observations["parent_sha256"])
    anchor = load("workcell-bore-offset-v1.json",baseline["parent_sha256"])
    parent = load("workcell-bore-phase-v1.json",anchor["parent_sha256"])
    sampling = load("workcell-bore-sampling-v1.json",parent["parent_sha256"])
    pin = load("workcell-pin-visibility-400.json",sampling["pin_sha256"])
    boxes,meshes = registration.geometry(export,pin,sorted(NAMES))
    cases = {}
    for label,layout in observations["cases"].items():
        points = {k:v["observed_um"] for k,v in layout["sites"].items()}
        rows = {}
        for name in sorted(NAMES):
            deltas = perturbations(points,name)
            box = boxes[name]
            axis = box.mean(axis=0)[[0,2]]
            responses = []
            for delta in deltas:
                response = offset.assess(meshes[name],axis+delta*1e-6,pin["pin_diameter_mm"]/2000,
                                         box[1,1],sampling["cases"][name]["contact"]["depth_mm"],
                                         sampling["target_mm"])
                responses.append(max(v["phase_fraction"] for v in response.values()))
            spread = float(np.linalg.norm(deltas,axis=1).max())
            rows[name] = dict(deltas_um=deltas.tolist(),max_change_um=spread,
                              adverse_fractions=responses,geometry_warning=max(responses)>0,
                              spread_warning=spread>=10.)
        for name,row in rows.items():
            ref = layout["sites"][name]
            row["observed_failure"] = any(ref[k]["phase_fraction"]>0 for k in ("early","late"))
        cases[label] = rows
    return dict(schema="daedalus.bore_stability.v1",parent_sha256=PARENT,cases=cases,
                scope="Withhold target, then remove each first-index group. Assume the central estimate "
                "is correct when propagating alternative corrections. Compare to a 10 um spread warning. "
                "No true translation or depth outcome used to predict. Same-scene retrospective analysis.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
