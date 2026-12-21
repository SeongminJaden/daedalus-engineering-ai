"""Estimate a common XZ camera translation from other bushings in WEB 400."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_bore_offset as offset

PARENT = "5ab6ff03ce255e082361a7332cf7d7fa0a51d4bd14c219a4c95ee8bc74fb4eb8"


def estimate(displacements, held_out):
    points = np.asarray([v for k,v in displacements.items() if k!=held_out])
    if held_out not in displacements or points.shape!=(35,2) or not np.isfinite(points).all():
        raise ValueError("Expected 35 other finite landmark displacements")
    return np.median(points,axis=0)


def geometry(export,pin,names):
    prior = offset.phase.prior
    raw = export.read_bytes()
    src = (prior.pixels.labels.ROOT/"complex-workcell-001.glb").read_bytes()
    if sha256(raw).hexdigest()!=pin["candidate_sha256"] or sha256(src).hexdigest()!=pin["source_sha256"]:
        raise ValueError("Wrong workcell")
    source = prior.pixels.labels.load(src)
    meshes = {}
    for mesh in prior.pixels.labels.load(raw).dump():
        name = prior.bushing_name(mesh)
        if name in names:
            if name in meshes:
                raise ValueError("Duplicate bushing")
            meshes[name] = mesh
    boxes = {n:prior.bounds(source,n) for n in names}
    return boxes,meshes


def study(export):
    prior = offset.phase.prior
    load = prior.pixels.archive
    anchor = load("workcell-bore-offset-v1.json",PARENT)
    parent = load("workcell-bore-phase-v1.json",anchor["parent_sha256"])
    sampling = load("workcell-bore-sampling-v1.json",parent["parent_sha256"])
    pin = load("workcell-pin-visibility-400.json",sampling["pin_sha256"])
    names = sorted(sampling["cases"])
    boxes,meshes = geometry(export,pin,names)
    shift = np.array([25.,0.])
    observed = {n:shift+1e6*(meshes[n].bounds-boxes[n]).mean(axis=0)[[0,2]] for n in names}
    cases = {}
    for name in names:
        center = boxes[name].mean(axis=0)[[0,2]]
        delta = estimate(observed,name)
        row = dict(observed_um=observed[name].tolist(),estimated_um=delta.tolist())
        for label,error in (("raw",shift),("corrected",shift-delta)):
            row[label] = offset.assess(meshes[name],center+error*1e-6,pin["pin_diameter_mm"]/2000,
                                       boxes[name][1,1],sampling["cases"][name]["contact"]["depth_mm"],
                                       sampling["target_mm"])
        cases[name] = row
    return dict(schema="daedalus.bore_registration.v1",parent_sha256=PARENT,
                shift_um=shift.tolist(),rays=offset.COUNT,cases=cases,
                scope="Synthetic XZ translation added to observed export bounds centers. "
                "Subtract coordinate median displacement of 35 other centers relative to source. "
                "Fixed physical pin. Known correspondence, full mesh visibility, no rotation or pixel noise.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
