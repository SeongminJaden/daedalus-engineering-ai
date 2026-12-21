"""Propagate independent square-marker sampling into WEB 400 pin-depth checks."""
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_bore_stability as prior

PARENT = "329bd3cb01122fae5aa5fe09e5f04005f114aea1c12511f090fd9a22aba7622a"
offset = prior.offset


def marker(scene):
    mesh, = [m for m in scene.dump() if m.metadata["name"]=="tag17"]
    corners = set(product(*mesh.bounds[:,[0,2]].T))
    area = np.prod(mesh.extents[[0,2]])
    if (mesh.extents[1]!=0 or set(map(tuple,mesh.vertices[:,[0,2]]))!=corners
            or not np.isclose(mesh.area,area,atol=1e-12,rtol=0)):
        raise ValueError("Expected an axis-aligned rectangular marker")
    return mesh.bounds[:,[0,2]]


def estimate(edges,pitch,phase):
    if pitch<=0 or not np.isfinite(pitch):
        raise ValueError("Invalid pixel pitch")
    origin = np.asarray(phase)*pitch
    first = np.ceil((edges[0]-origin)/pitch)
    last = np.floor((edges[1]-origin)/pitch)
    if np.any(first>last):
        raise ValueError("No visible marker pixels")
    return origin+(first+last)*pitch/2


def inputs(export):
    labels = offset.phase.prior.pixels.labels
    load = offset.phase.prior.pixels.archive
    stability = load("workcell-bore-stability-v1.json",PARENT)
    views = load("workcell-bore-occlusion-v1.json",stability["parent_sha256"])
    baseline = load("workcell-bore-registration-v1.json",views["parent_sha256"])
    anchor = load("workcell-bore-offset-v1.json",baseline["parent_sha256"])
    parent = load("workcell-bore-phase-v1.json",anchor["parent_sha256"])
    sampling = load("workcell-bore-sampling-v1.json",parent["parent_sha256"])
    pin = load("workcell-pin-visibility-400.json",sampling["pin_sha256"])
    names = sorted(prior.NAMES)
    boxes,meshes = prior.registration.geometry(export,pin,names)
    center = marker(labels.load((labels.ROOT/"complex-workcell-001.glb").read_bytes())).mean(axis=0)
    shift = np.array(baseline["shift_um"])
    edges = (marker(labels.load(export.read_bytes()))-center)*1e6+shift
    return names,boxes,meshes,pin,sampling,shift,edges


def check(residual,names,boxes,meshes,pin,sampling):
    adverse = {}
    for name in names:
        box = boxes[name]
        axis = box.mean(axis=0)[[0,2]]+residual*1e-6
        result = offset.assess(meshes[name],axis,pin["pin_diameter_mm"]/2000,
                               box[1,1],sampling["cases"][name]["contact"]["depth_mm"],
                               sampling["target_mm"])
        if any(r["phase_fraction"]>0 for r in result.values()):
            adverse[name] = result
    return adverse


def study(export):
    names,boxes,meshes,pin,sampling,shift,edges = inputs(export)
    rows = []
    for pitch in (0,10,25,50):
        phases = product((np.arange(3)+.5)/3,repeat=2) if pitch else [None]
        for phase in phases:
            correction = estimate(edges,pitch,phase) if pitch else edges.mean(axis=0)
            residual = shift-correction
            adverse = check(residual,names,boxes,meshes,pin,sampling)
            rows.append(dict(pitch_um=pitch,phase=phase,estimated_um=correction.tolist(),
                             residual_um=residual.tolist(),adverse=adverse))
    return dict(schema="daedalus.bore_fiducial.v1",parent_sha256=PARENT,shift_um=shift.tolist(),
                observed_edges_um=edges.tolist(),sites=names,cases=rows,
                scope="Isolated tag17 footprint with perfect segmentation and known identity. "
                "Zero pitch uses exact edges. Other pitches sample nine pixel grid origins per pitch. "
                "Each origin checks all sites over continuous pin-ring rotation. No marker decoding.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
