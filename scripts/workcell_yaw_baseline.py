"""Size an independent two-point calibration bar against shared tray yaw."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_shared_yaw import ROOT, compare, first_loss, mean_yaw, prepare
from scripts.workcell_command_witness import marker_offsets, rotate


def required_mm(radius_um, clear_rad):
    if not np.isfinite([radius_um,clear_rad]).all() or radius_um<=0 or not 0<clear_rad<np.pi/2:
        raise ValueError("Expected a positive endpoint radius and acute angular allowance")
    return float(2*radius_um/np.sin(clear_rad)/1000)


def residual(baseline_mm, radius_um, bias, sign):
    """Construct tangent endpoint errors after the reference experiences the common rotation."""
    length = baseline_mm*1000
    if sign not in (-1,1) or not np.isfinite([length,radius_um,bias]).all() or not 0<=2*radius_um<length:
        raise ValueError("Invalid orientation reference")
    vector = rotate(np.array([length,0.]),bias)
    errors = marker_offsets(vector,-sign*np.arcsin(2*radius_um/length))
    measured = vector+errors[1]-errors[0]
    if np.linalg.norm(errors,axis=1).max()>radius_um+1e-8:
        raise ValueError("Reference endpoint outside disk")
    return float(np.angle(np.exp(1j*(bias-np.arctan2(measured[1],measured[0])))))


def analyze(frame,observed,opposite):
    event,fixed,other,length,slack = prepare(frame,observed,opposite)
    shift = frame.normals@event["rows"][1]["translation_um"]
    rows = []
    for radius in (0.,5.):
        angle,half = mean_yaw(fixed,other,length,radius)
        lever,gaps = slack(angle)
        lo,hi,_ = first_loss(lever,gaps-shift,frame.normals,half)
        minimum = required_mm(5.,lo)
        trials = []
        for baseline in (250,300,500,550):
            def replay(sign):
                delta = residual(baseline,5.,.0001,sign)
                return float((slack(angle+delta+sign*half)[1]-shift).min())
            worst = min(replay(-1),replay(1))
            certified = np.arcsin(10/(baseline*1000))<=lo
            if certified and worst<=0:
                raise ValueError("Calibration bound disagrees with replay")
            trials.append(dict(baseline_mm=baseline,guaranteed_clear=bool(certified),endpoint_replay_um=worst))
        rows.append(dict(restored_radius_um=radius,clear_urad=lo*1e6,contact_urad=hi*1e6,
                         sufficient_baseline_mm=minimum,tests=trials))
    return dict(tray=event["tray"],cases=rows)


def study(visual, *, candidate=False):
    frame,results = compare(visual,candidate,analyze)
    return dict(schema="daedalus.workcell_yaw_baseline.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],results=results,
                scope="Known bar direction, exact datum, 5 um reference endpoint disks. Both bar and tray "
                      "share a common yaw. Signed tangent examples use +100 urad. Clearance certificates "
                      "use the continuous angular bound, independent of the example bias. Synthetic only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
