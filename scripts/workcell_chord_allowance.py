"""Bound either chord direction under two-edge yaw recovery and a short reference."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_command_witness import maximizing_angle, rotate
from scripts.workcell_edge_dropout import ORIGIN, TARGETS, envelope, threshold
from scripts.workcell_edge_recovery import ROOT, compare, mean_yaw, prepare


def analyze(frame, observed, opposite):
    event, fixed, other, length, slack = prepare(frame, observed, opposite)
    original = event["rows"][1]
    axes = (frame.axes - ORIGIN) * 1e6
    radial = axes[np.linalg.norm(axes, axis=1).argmax()]
    radius = np.linalg.norm(radial)
    angle, half = mean_yaw(fixed, other, length, 5.)
    width = half + 2e-6 + np.arcsin(10 / 550000)
    lever, gaps = slack(angle)
    for i, v in enumerate(lever):
        if np.linalg.norm(v):
            gaps[i] -= envelope(v, frame.normals, 2*np.linalg.norm(v)*np.sin(width/2))
    allowance = .5
    lo, hi, index, _ = threshold(gaps - allowance, radial, frame.normals)
    safe = np.floor(lo * 100) / 100

    def minimum(limit):
        return float((gaps - envelope(radial, frame.normals, limit)).min())

    # Reconstruct actual signed rotations at the first limiting target and face.
    face = int((gaps[index] - envelope(radial, frame.normals, hi)).argmin())
    normal = frame.normals[face]
    yaw = maximizing_angle(lever[index], normal, width)
    phi = maximizing_angle(radial, normal, 2*np.arcsin(hi/(2*radius)))
    shift = rotate(radial, phi) - radial
    witness = float(slack(angle+yaw)[1][index, face] - shift@normal)
    if not (minimum(lo) > allowance >= minimum(hi) and abs(witness-minimum(hi)) < 1e-7
            and minimum(safe) > allowance >= minimum(safe+.01)):
        raise ValueError("First loss failed independent signed replay")
    return dict(tray=event["tray"], original_chord_um=original["chord_limit_um"],
                original_margin_um=float((gaps-frame.normals@original["translation_um"]).min()),
                clear_um=lo, loss_um=hi, command_limit_um=safe,
                reduction_um=original["chord_limit_um"]-safe, minimum_um=minimum(safe),
                next_minimum_um=minimum(safe+.01), target=TARGETS[index], face=face,
                witness=dict(yaw_rad=yaw, chord_angle_rad=phi, margin_um=witness))


def study(visual, *, candidate=False):
    frame, results = compare(visual, candidate, analyze)
    return dict(schema="daedalus.workcell_chord_allowance.v1", source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest, collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest == frame.ref["visual_sha256"], results=results,
                scope="Either chord sign with fixed first-edge errors and exact center. Restored edge "
                      "and 550 mm reference endpoint radii 5 um, direction uncertainty 2 urad. "
                      "Strict 0.5 um clearance across five tray targets. Synthetic geometry only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
