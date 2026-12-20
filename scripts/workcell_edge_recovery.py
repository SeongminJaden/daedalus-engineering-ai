"""Restore an opposite edge without changing the original contact perturbation."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_edge_contact import ROOT, TARGETS, envelope, observe, reconstruct, registration, select
from scripts.workcell_edge_rule import turn


def mean_yaw(fixed, other, length_um, radius_um):
    if not np.isfinite([fixed,other,length_um,radius_um]).all() or radius_um<0 or length_um<=2*radius_um:
        raise ValueError("Unresolved restored edge")
    width = np.arcsin(2*radius_um/length_um)
    diff = np.angle(np.exp(1j*(other-fixed)))
    if abs(diff)+width >= np.pi-1e-12:
        raise ValueError("Opposite directions may cancel")
    return fixed+diff/2,width/2


def prepare(frame, observed, opposite):
    event = reconstruct(frame,observed)
    tray = event["tray"]
    first,second = observed[tray],opposite[tray]
    changed = first["measured"]+np.asarray(event["endpoint_offsets_um"])*1e-6
    fixed = turn(first["edge"],changed)
    other = turn(second["edge"],second["measured"])
    start = 0
    for group,center,_,commands in frame.trays:
        if str(group)==tray:
            break
        start += len(commands)
    else:
        raise ValueError("Missing tray")
    ix = slice(start,start+len(commands),2)
    base = (frame.commands[ix]-center)*1e6
    nominal = (first["nominal"][list(TARGETS)]-center)*1e6
    def slack(angle):
        c,s = np.cos(angle),np.sin(angle)
        lever = nominal@np.array([[c,s],[-s,c]])
        return lever,frame.slack[ix]-(lever-base)@frame.normals.T
    return event, fixed, other, second["length_um"], slack


def replay(frame, observed, opposite):
    event,fixed,other,length,slack = prepare(frame,observed,opposite)
    tray = event["tray"]
    _,single = slack(fixed)
    cases = []
    for radius in (0.,5.):
        angle,half = mean_yaw(fixed,other,length,radius)
        lever,gaps = slack(angle)
        for i,v in enumerate(lever):
            if np.linalg.norm(v)>0:
                gaps[i] -= envelope(v,frame.normals,2*np.linalg.norm(v)*np.sin(half/2))
        rows = []
        for row in event["rows"]:
            shift = frame.normals@row["translation_um"]
            if not np.allclose((single-shift).min(axis=1),row["margins_um"],atol=1e-7,rtol=0):
                raise ValueError("Original contact failed independent rotation check")
            rows.append(dict(chord_limit_um=row["chord_limit_um"],margins_um=(gaps-shift).min(axis=1).tolist()))
        cases.append(dict(restored_radius_um=radius,mean_halfwidth_urad=float(half*1e6),rows=rows))
    return dict(tray=tray,target=event["target"],endpoint_offsets_um=event["endpoint_offsets_um"],cases=cases)


def compare(visual,candidate,analyze):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    def capture(n,o,e,m):
        return dict(nominal=n,edge=e,measured=m,**observe(n,o,e,m))
    results = []
    for scene,data in (("source",raw),("visual",visual)):
        frame = registration(data,candidate or scene=="source")
        sides = [select(raw,data,selector=capture,opposite=b) for b in (False,True)]
        for i,name in enumerate(("min_z","max_z")):
            results.append(dict(scene=scene,original=name,**analyze(frame,sides[i],sides[1-i])))
    return frame,results


def study(visual, *, candidate=False):
    frame,results = compare(visual,candidate,replay)
    return dict(schema="daedalus.workcell_edge_recovery.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],target_order=list(TARGETS),results=results,
                scope="Original edge retains its limiting offsets and all three chord translations. "
                      "Restore opposite observed edge with zero or 5 um added endpoint uncertainty. "
                      "Circular mean about the fixed tray datum. Separate per-target lower bounds.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
