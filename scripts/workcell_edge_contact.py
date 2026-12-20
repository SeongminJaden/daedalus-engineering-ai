"""Reconstruct first contact with a single observed tray edge and a shared chord."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_bound import projection
from scripts.workcell_command_witness import estimate, marker_offsets, maximizing_angle, rotate
from scripts.workcell_edge_dropout import ORIGIN, ROOT, TARGETS, assess, envelope, observe, registration, select


def reconstruct(frame, observed):
    event = assess(frame,[observed])
    tray = event["limiting_tray"]
    target = TARGETS.index(event["target"])
    limit = event["contact_limit_um"]
    start = 0
    for group,center,_,commands in frame.trays:
        if str(group)==tray:
            break
        start += len(commands)
    else:
        raise ValueError("Missing limiting tray")
    data = observed[tray]
    edge,measured = data["edge"],data["measured"]
    vector = (measured[1]-measured[0])*1e6
    span = np.linalg.norm(vector)
    def refit(offsets):
        changed = measured+offsets*1e-6
        return (estimate(edge,changed,data["nominal"][list(TARGETS)])-estimate(edge,changed,center))*1e6
    lever = refit(np.zeros((2,2)))
    ix = slice(start,start+len(commands),2)
    base = (frame.commands[ix]-center)*1e6
    axes = (frame.axes-ORIGIN)*1e6
    radial = axes[np.linalg.norm(axes,axis=1).argmax()]
    slack = frame.slack[ix][target]-frame.normals@(lever[target]-base[target])
    gaps = slack-envelope(radial,frame.normals,limit)-projection(lever[target],frame.normals,span,5.)
    face = int(gaps.argmin())
    normal = frame.normals[face]
    angle = maximizing_angle(lever[target],normal,np.arcsin(10/span))
    offsets = marker_offsets(vector,angle)
    motion = refit(offsets)-base
    rows = []
    for d in (limit-.01,limit,limit+.01):
        phi = maximizing_angle(radial,normal,2*np.arcsin(d/(2*np.linalg.norm(radial))))
        shift = rotate(radial,phi)-radial
        margins = frame.slack[ix]-(motion+shift)@frame.normals.T
        rows.append(dict(chord_limit_um=d,translation_um=shift.tolist(),
                         margins_um=margins.min(axis=1).tolist(),facet_gap_um=float(margins[target,face])))
    if (np.linalg.norm(offsets,axis=1).max()>5+1e-8 or abs(rows[1]["facet_gap_um"])>1e-7
            or min(rows[0]["margins_um"])<=0 or rows[2]["margins_um"][target]>=0):
        raise ValueError("Explicit perturbation failed first-contact replay")
    return dict(tray=tray,target=event["target"],facet=face,endpoint_offsets_um=offsets.tolist(),rows=rows)


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    def capture(n,o,e,m):
        return dict(nominal=n,edge=e,measured=m,**observe(n,o,e,m))
    cases = []
    for scene,data in (("source",raw),("visual",visual)):
        frame = registration(data,candidate or scene=="source")
        for side in (False,True):
            observed = select(raw,data,selector=capture,opposite=side)
            cases.append(dict(scene=scene,available="max_z" if side else "min_z",**reconstruct(frame,observed)))
    return dict(schema="daedalus.workcell_edge_contact.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],target_order=list(TARGETS),cases=cases,
                scope="One shared endpoint pair per tray. Refit centered commands at both 5 um endpoint "
                      "bounds and replay the limiting chord at contact and 0.01 um either side.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
