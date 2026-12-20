"""Bound four-corner least-squares yaw at fixed tray center and translation."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_bound import ORIGIN, envelope, projection, registration, select
from scripts.workcell_tray_ablation import ROOT, TARGETS, classify, controls, replay, witnesses


def fit(nominal, observed):
    """Return planar rotation and equivalent span in input units."""
    x = np.asarray(nominal)-np.mean(nominal,axis=0)
    y = np.asarray(observed)-np.mean(observed,axis=0)
    if x.shape!=(4,2) or y.shape!=(4,2) or not np.isfinite([x,y]).all():
        raise ValueError("Four finite pairs required")
    a = np.sum(x*y)
    b = x[:,0]@y[:,1]-x[:,1]@y[:,0]
    norm = np.hypot(a,b)
    if norm<=0:
        raise ValueError("Unresolved rotation")
    # Each corner disk contributes a disk of radius error * |x_i| to (a,b).
    return np.array([[a,b],[-b,a]])/norm, 2*norm/np.linalg.norm(x,axis=1).sum()


def evaluate(raw, visual, records, candidate, *, rotation_override=None, span_override=None):
    frame = registration(visual,candidate)
    points = select(raw,visual,selector=lambda n,o,*_:dict(nominal=n,observed=o))
    corners = [0,2,6,8]
    trays = {}
    start = 0
    for group,center,_,commands in frame.trays:
        data = points[str(group)]
        nominal = data["nominal"]
        rotation,span = fit(nominal[corners],data["observed"][corners])
        if rotation_override is not None:
            rotation = rotation_override(str(group),rotation)
        lever = (nominal[list(TARGETS)]-center)@rotation*1e6
        ix = slice(start,start+len(commands),2)
        change = lever-(frame.commands[ix]-center)*1e6
        slack = frame.slack[ix]-change@frame.normals.T
        trays[str(group)] = (lever,span*1e6,slack)
        start += len(commands)
    results = []
    for w in records:
        lever,span,slack = trays[w["tray"]]
        if "chord_limit_um" in w:
            if "translation_um" in w:
                raise ValueError("Specify one translation model")
            axes = (frame.axes-ORIGIN)*1e6
            radial = axes[np.linalg.norm(axes,axis=1).argmax()]
            shift = envelope(radial,frame.normals,w["chord_limit_um"])
        else:
            shift = frame.normals@w["translation_um"]
        rows = []
        for radius in (0.,1.,2.,5.):
            effective = span if span_override is None else span_override(w["tray"],span,radius)
            gaps = [float((g-shift-projection(v,frame.normals,effective,radius)).min())
                    for v,g in zip(lever,slack,strict=True)]
            rows.append(dict(radius_um=radius,margins_um=gaps,tray_clear=min(gaps)>0))
        results.append(rows)
    return results


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = witnesses(visual,candidate=candidate)
    records = report["records"]
    trials = replay(raw,visual,[r for w in records for r in controls(w)],candidate)
    active = [i for i in range(len(records)) if classify(trials[4*i:4*i+4])["combined_only"]]
    selected = [records[i] for i in active]
    source = evaluate(raw,raw,selected,True)
    exported = evaluate(raw,visual,selected,candidate)
    cases = [dict(witness_index=i,tray=records[i]["tray"],source=a,visual=b)
             for i,a,b in zip(active,source,exported,strict=True)]
    keys = ("source_sha256","visual_sha256","collision_sha256","matches_web_400")
    return dict(schema="daedalus.workcell_corner_bound.v1",**{k:report[k] for k in keys},
                cases=cases,target_order=list(TARGETS),witness_schema=report["schema"],
                scope="Fit yaw from four corrected corners about an independent tray datum. "
                      "Replace original marker perturbations by independent disks around all four "
                      "observations. Keep each combined-only witness translation fixed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
