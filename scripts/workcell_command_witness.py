"""Construct separate limiting perturbations for each tray command."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_bound import ORIGIN, ROOT, envelope, projection, registration, select
from scripts.workcell_marker_pair import estimate


def maximizing_angle(vector, normal, limit):
    cross = vector[0]*normal[1]-vector[1]*normal[0]
    return np.clip(np.arctan2(cross, vector@normal), -limit, limit)


def rotate(v, angle):
    return np.cos(angle)*v + np.sin(angle)*np.array([-v[1], v[0]])


def marker_offsets(vector, angle):
    # Orthogonal projection onto the desired ray minimizes endpoint motion.
    delta = (np.cos(angle)*rotate(vector,angle)-vector)/2
    return np.stack((-delta,delta))


def study(visual, *, candidate=False):
    frame = registration(visual,candidate)
    markers = select((ROOT/"complex-workcell-001.glb").read_bytes(),visual,
                     selector=lambda n,o,*_: dict(nominal=n,observed=o))
    axes = (frame.axes-ORIGIN)*1e6
    radial = axes[np.linalg.norm(axes,axis=1).argmax()]
    shift = envelope(radial,frame.normals,5.)
    angle = 2*np.arcsin(5/(2*np.linalg.norm(radial)))
    records = []
    for group, center, _, commands in frame.trays:
        data = markers[str(group)]
        nominal = data["nominal"]
        for j, command in enumerate(commands):
            i = len(records)
            target = (1,3,4,5,7)[j//2]
            pair = ([0,8],[2,6])[j%2]
            observed = data["observed"][pair]
            vector = (observed[1]-observed[0])*1e6
            span = np.linalg.norm(vector)
            lever = (command-center)*1e6
            margins = frame.slack[i]-shift-projection(lever,frame.normals,span,5.)
            face = int(margins.argmin())
            normal = frame.normals[face]
            theta = maximizing_angle(lever,normal,np.arcsin(10/span))
            offsets = marker_offsets(vector,theta)
            phi = maximizing_angle(radial,normal,angle)
            displacement = rotate(radial,phi)-radial
            changed = observed+offsets*1e-6
            def fit(p):
                return estimate(nominal[pair],changed,p)
            replay = center+fit(nominal[target])-fit(center)
            motion = (replay-command)*1e6+displacement
            gaps = frame.slack[i]-frame.normals@motion
            if (max(np.linalg.norm(offsets,axis=1).max(),np.linalg.norm(displacement)) > 5+1e-8
                    or abs(gaps.min()-margins[face])>1e-7 or abs(gaps[face]-margins[face])>1e-7):
                raise ValueError("Limiting perturbation did not reproduce the command bound")
            records.append(dict(tray=str(group),target=target,markers=pair,face=face,
                                marker_offsets_um=offsets.tolist(),translation_um=displacement.tolist(),
                                margin_um=float(margins[face]),replayed_um=float(gaps.min()),
                                translation_only_min_um=float((frame.slack[i]-shift).min())))
    return dict(schema="daedalus.workcell_command_witness.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"],records=records,
                scope="Per-command XZ offsets on corrected markers and independent chord translation, "
                      "each limited to 5 um. Fixed center, 19.96 mm diameter. Separate realizations.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
