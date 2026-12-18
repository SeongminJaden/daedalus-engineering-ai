"""Rotate all tray commands about the common XZ frame origin at matched center displacements."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_tray_bias import (
    CHECK, ORIGIN, RADIUS, ROOT, alternate, centres, fit, inputs, invert, registered_trays,
)


def rotate(points, angle):
    c, s = np.cos(angle), np.sin(angle)
    return ORIGIN + (points-ORIGIN) @ np.array([[c, s], [-s, c]])


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    markers = np.stack((CHECK, ORIGIN + [.62 * RADIUS, 0.]))
    observed = invert(alternate(centres(visual, keys)), fit(markers, alternate(markers)))
    trays = list(registered_trays(nominal, observed, groups))
    centers = np.array([t[1] for t in trays])
    radius = np.linalg.norm(centers-ORIGIN, axis=1).max()
    commands = np.vstack([t[3] for t in trays])
    targets = axes[np.concatenate([t[2] for t in trays])]

    def gaps(points):
        return ((support-(points-targets) @ normals.T).min(axis=1)-.00998)*1e6

    original = gaps(commands)
    cases = []
    for distance in (5,10,15,20):
        for sign in (-1, 1):
            angle = sign*2*np.arcsin(distance*1e-6/(2*radius))
            shifts = rotate(centers, angle)-centers
            full = rotate(commands, angle)
            center_only = commands + np.repeat(shifts, [len(t[2]) for t in trays], axis=0)
            values = gaps(full)
            cases.append(dict(center_limit_um=distance, angle_urad=float(angle*1e6),
                              center_shifts_um=(shifts*1e6).tolist(),
                              maximum_command_shift_um=float(np.linalg.norm(full-commands, axis=1).max()*1e6),
                              center_only_clear=int((gaps(center_only)>0).sum()), clear=int((values>0).sum()),
                              lost=np.flatnonzero((original>0)&(values<=0)).tolist(),
                              gained=np.flatnonzero((original<=0)&(values>0)).tolist()))
    return dict(schema="daedalus.workcell_frame_yaw.v1", source_sha256=ref["source_sha256"],
                visual_sha256=digest, collision_sha256=ref["collision_sha256"], diameter_mm=19.96,
                matches_web_400=digest==ref["visual_sha256"], pivot_xz_m=ORIGIN.tolist(),
                farthest_center_m=float(radius), initial_gaps_um=original.tolist(), cases=cases,
                scope="Synthetic planar rotation from X toward Z for positive angles. Same command order as "
                      "the tray bias sweep. Center-only comparison translates each tray without turning it.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
