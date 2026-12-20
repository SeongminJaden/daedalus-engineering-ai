"""How much common orientation error removes the benefit of the restored edge?"""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_edge_recovery import ROOT, TARGETS, compare, envelope, mean_yaw, prepare


def first_loss(lever, gaps, normals, half):
    def worst(extra):
        return np.array([(row-envelope(v,normals,2*np.linalg.norm(v)*np.sin((half+extra)/2))).min()
                         if np.linalg.norm(v) else row.min() for v,row in zip(lever,gaps,strict=True)])
    lo,hi = 0.,.001
    initial = worst(lo)
    if initial.min()<=0 or worst(hi).min()>0:
        raise ValueError("No clear-to-contact bracket through 1 mrad")
    for _ in range(32):
        mid = (lo+hi)/2
        if worst(mid).min()>0:
            lo = mid
        else:
            hi = mid
    return lo,hi,initial


def analyze(frame, observed, opposite):
    event,fixed,other,length,slack = prepare(frame,observed,opposite)
    contact = event["rows"][1]
    shift = frame.normals@contact["translation_um"]
    cases = []
    for radius in (0.,5.):
        angle,half = mean_yaw(fixed,other,length,radius)
        lever,gaps = slack(angle)
        lo,hi,initial = first_loss(lever,gaps-shift,frame.normals,half)
        # Verify that a single signed realization attains contact on the tray.
        def replay(sign):
            return (slack(angle+sign*(hi+half))[1]-shift).min(axis=1)
        sign = min((-1,1),key=lambda k:replay(k).min())
        margins = replay(sign)
        if abs(margins.min())>1e-7:
            raise ValueError("Shared yaw failed to reproduce limiting contact")
        cases.append(dict(restored_radius_um=radius,initial_minimum_um=float(initial.min()),
                          clear_bound_urad=lo*1e6,contact_bound_urad=hi*1e6,
                          signed_bias_urad=sign*hi*1e6,restored_edge_turn_urad=sign*2*half*1e6,
                          contact_target=TARGETS[int(margins.argmin())],margins_um=margins.tolist()))
    return dict(tray=event["tray"],translation_um=contact["translation_um"],cases=cases)


def study(visual, *, candidate=False):
    frame,results = compare(visual,candidate,analyze)
    return dict(schema="daedalus.workcell_shared_yaw.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],target_order=list(TARGETS),results=results,
                scope="Original single-edge contact translation fixed. Add a common calibration angle "
                      "to both edge directions after endpoint offsets. Tray center unchanged. "
                      "Each row gives the first possible loss for either sign, with a signed replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
