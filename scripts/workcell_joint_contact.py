"""Find first contact along straight ramps of combined-only tray perturbations."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_witness import registration, select
from scripts.workcell_tray_ablation import ROOT, TARGETS, classify, controls, replay, witnesses


def bracket(slack, normals, lever, span, delta, translation):
    length = np.linalg.norm(span)
    drift = np.linalg.norm(delta)
    if length <= drift or not np.isfinite([length,drift]).all():
        raise ValueError("Marker direction can become undefined")
    # For u(t) = normalize(span+t*delta), ||u''|| <= 3 ||delta||² / min_length².
    curvature = 3*np.linalg.norm(lever)*(drift/(length-drift))**2
    tangent = np.array([-lever[1],lever[0]])
    def gaps(t):
        v = span+t*delta
        denominator = length*np.linalg.norm(v)
        c = span@v/denominator
        s = (span[0]*v[1]-span[1]*v[0])/denominator
        return slack-normals@((c-1)*lever+s*tangent+t*translation)
    end = gaps(1.)
    if not (slack.min()>0 and end.min()<=0):
        raise ValueError("Expected clear start and blocked end")
    # Each facet stays positive by interpolation or decreases throughout the ramp.
    if not np.all((np.minimum(slack,end)>curvature/8) | (end-slack < -curvature/2)):
        raise ValueError("Cannot exclude earlier contact")
    lo,hi = 0.,1.
    for _ in range(30):
        mid = (lo+hi)/2
        if gaps(mid).min()>0:
            lo = mid
        else:
            hi = mid
    return dict(clear_scale=lo,blocked_scale=hi,facet=int(gaps(hi).argmin()),
                clear_gap_um=float(gaps(lo).min()),blocked_gap_um=float(gaps(hi).min()))


def study(visual, *, candidate=False, solver=bracket):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    report = witnesses(visual,candidate=candidate)
    frame = registration(visual,candidate)
    points = select(raw,visual,selector=lambda n,o,*_:dict(observed=o))
    rows = replay(raw,visual,[t for w in report["records"] for t in controls(w)],candidate)
    locations = [(str(g),center) for g,center,_,commands in frame.trays for _ in commands]
    cases = []
    for i,w in enumerate(report["records"]):
        tray, pair = w["tray"],w["markers"]
        block = rows[4*i:4*i+4]
        for target in classify(block)["combined_only"]:
            j = next(k for k,(g,_) in enumerate(locations) if g==tray)+2*TARGETS.index(target)+pair[0]//2
            span = np.diff(points[tray]["observed"][pair],axis=0)[0]*1e6
            delta = np.diff(w["marker_offsets_um"],axis=0)[0]
            lever = (frame.commands[j]-locations[j][1])*1e6
            result = solver(frame.slack[j],frame.normals,lever,span,delta,np.array(w["translation_um"]))
            cases.append(dict(witness_index=i,tray=tray,markers=pair,target=target,**result))
    keys = ("source_sha256","visual_sha256","collision_sha256","matches_web_400")
    return dict(schema="daedalus.workcell_joint_contact.v1",**{k:report[k] for k in keys},cases=cases,
                scope="Linear scaling of corrected marker offsets and the translation vector together. "
                      "Only targets clear in all three controls. Fixed datum. Numerical brackets in double precision.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
