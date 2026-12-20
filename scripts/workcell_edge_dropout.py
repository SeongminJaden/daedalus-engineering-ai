"""Measure translation tolerance with one or both tray edges available."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_bound import ORIGIN, envelope, registration, select
from scripts.workcell_edge_blend import ROOT, edge_reference, observe
from scripts.workcell_tray_replay import TARGETS


def threshold(slack, radial, normals):
    def margins(limit):
        return (slack-envelope(radial,normals,limit)).min(axis=1)
    lo,hi = 0.,20.
    if margins(lo).min()<=0 or margins(hi).min()>0:
        raise ValueError("First loss outside the 0 to 20 um sweep")
    for _ in range(32):
        mid = (lo+hi)/2
        if margins(mid).min()>0:
            lo = mid
        else:
            hi = mid
    return lo,hi,int(margins(hi).argmin()),[margins(d) for d in (5.,10.,15.)]


def command_slack(frame, sides, extra_yaw=0.):
    if not np.isfinite(extra_yaw) or not 0 <= extra_yaw < np.pi/2:
        raise ValueError("Invalid reference uncertainty")
    axes = (frame.axes-ORIGIN)*1e6
    radial = axes[np.linalg.norm(axes,axis=1).argmax()]
    all_slack,labels = [],[]
    start = 0
    for group,center,_,commands in frame.trays:
        edges = [s[str(group)] for s in sides]
        if len(edges)==1:
            angle = edges[0]["edge_turn_urad"]*1e-6
            length = edges[0]["length_um"]
            if length<=10. or not np.isfinite([length,angle]).all():
                raise ValueError("Unresolved single edge")
            half = np.arcsin(10./length)
            c,s = np.cos(angle),np.sin(angle)
            rotation = np.array([[c,s],[-s,c]])
        else:
            rotation,half = edge_reference(edges,5.)
        half += extra_yaw
        for j,target in enumerate(TARGETS):
            i = start+2*j
            lever = (sides[0][str(group)]["nominal"][target]-center)@rotation*1e6
            offset = lever-(frame.commands[i]-center)*1e6
            radius = np.linalg.norm(lever)
            motion = envelope(lever,frame.normals,2*radius*np.sin(half/2)) if radius else 0.
            all_slack.append(frame.slack[i]-frame.normals@offset-motion)
            labels.append((str(group),target))
        start += len(commands)
    return np.array(all_slack),radial,labels


def assess(frame, sides):
    slack,radial,labels = command_slack(frame,sides)
    lo,hi,i,rows = threshold(slack,radial,frame.normals)
    return dict(clear_limit_um=lo,contact_limit_um=hi,limiting_tray=labels[i][0],target=labels[i][1],
                samples=[dict(limit_um=d,minimum_um=float(r.min()),clear=int((r>0).sum()))
                         for d,r in zip((5,10,15),rows,strict=True)])


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    cases = []
    def capture(n,o,e,m):
        return dict(nominal=n,**observe(n,o,e,m))
    for scene,data in (("source",raw),("visual",visual)):
        frame = registration(data,candidate or scene=="source")
        sides = [select(raw,data,selector=capture,opposite=opposite) for opposite in (False,True)]
        for mode,available in (("min_z",sides[:1]),("max_z",sides[1:]),("paired",sides)):
            cases.append(dict(scene=scene,available=mode,**assess(frame,available)))
    return dict(schema="daedalus.workcell_edge_dropout.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],cases=cases,
                scope="Suppress one observed top edge on all trays after association. Hold the tray datum "
                      "fixed. Bound corrected endpoints by 5 um disks and both continuous chord paths. "
                      "Translation brackets locate first loss of guaranteed clearance, not camera detections.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
