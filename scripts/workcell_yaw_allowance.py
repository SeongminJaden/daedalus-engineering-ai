"""Trade calibration bar length against minimum clearance and direction uncertainty."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_yaw_baseline import ROOT, compare, first_loss, mean_yaw, prepare, required_mm
from scripts.workcell_diagonal_policy import envelope


def sizing(clear_rad,contact_rad,direction_urad):
    if not np.isfinite([clear_rad,contact_rad,direction_urad]).all() or not (
            0<=clear_rad<contact_rad<np.pi/2 and direction_urad>=0):
        raise ValueError("Invalid angular bounds")
    direction = direction_urad*1e-6
    if direction>=contact_rad:
        return dict(status="direction_exhausts_allowance")
    if direction>=clear_rad:
        return dict(status="unresolved_bracket")
    available = clear_rad-direction
    return dict(status="finite",sufficient_mm=required_mm(5.,available),
                endpoint_radius_at_550mm_um=float(275000*np.sin(available)))


def analyze(frame,observed,opposite):
    event,fixed,other,length,slack = prepare(frame,observed,opposite)
    shift = frame.normals@event["rows"][1]["translation_um"]
    angle,half = mean_yaw(fixed,other,length,5.)
    lever,gaps = slack(angle)
    gaps = gaps-shift
    def minimum(extra):
        return min(float((g-envelope(v,frame.normals,2*np.linalg.norm(v)*np.sin((half+extra)/2))).min())
                   if np.linalg.norm(v) else float(g.min()) for v,g in zip(lever,gaps,strict=True))
    initial = minimum(0.)
    rows = []
    for allowance in (0.,.5,1.,1.5):
        if initial<=allowance:
            rows.append(dict(allowance_um=allowance,status="insufficient_initial_clearance"))
            continue
        lo,hi,_ = first_loss(lever,gaps-allowance,frame.normals,half)
        trials = []
        for direction in (0,2,5,10,20):
            result = sizing(lo,hi,direction)
            gap = minimum(direction*1e-6+np.arcsin(10/550000))
            if result["status"]=="finite":
                baseline = np.ceil(result["sufficient_mm"])
                verified = minimum(direction*1e-6+np.arcsin(.01/baseline))
                if verified<=allowance:
                    raise ValueError("Rounded reference length fails direct margin replay")
                result.update(rounded_mm=int(baseline),verified_minimum_um=verified)
            trials.append(dict(direction_urad=direction,minimum_at_550mm_um=gap,**result))
        rows.append(dict(allowance_um=allowance,status="bracketed",clear_urad=lo*1e6,
                         contact_urad=hi*1e6,trials=trials))
    return dict(tray=event["tray"],initial_minimum_um=initial,cases=rows)


def study(visual, *, candidate=False):
    frame,results = compare(visual,candidate,analyze)
    return dict(schema="daedalus.workcell_yaw_allowance.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],results=results,
                scope="Strict clearance allowances at the original single-edge contact translation. "
                      "Both restored-edge and bar endpoint radii are 5 um. Independent bounded error "
                      "in the assigned bar direction adds to the angular measurement bound. Exact datum.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
