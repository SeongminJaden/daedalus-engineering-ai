"""Separate direction and length of each rigid yaw displacement with two synthetic controls."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_frame_yaw import ORIGIN, registration, rotate


def fields(delta, reference):
    lengths = np.linalg.norm(delta, axis=1, keepdims=True)
    if not np.isfinite(lengths).all() or np.any(lengths == 0):
        raise ValueError("A zero or nonfinite displacement has no usable direction")
    unit = delta/lengths
    return dict(translation=np.broadcast_to(delta[reference], delta.shape),
                local_direction=unit*lengths[reference],
                local_length=lengths*unit[reference], yaw=delta)


def study(visual, *, candidate=False):
    frame = registration(visual, candidate)
    ref, digest = frame.ref, frame.digest
    commands, index, gaps = frame.commands, frame.farthest, frame.gaps
    radius = np.linalg.norm(commands[index]-ORIGIN)
    cases = []
    for limit in (5, 10, 15, 20):
        for sign in (-1, 1):
            angle = sign*2*np.arcsin(limit*1e-6/(2*radius))
            shifts = fields(rotate(commands, angle)-commands, index)
            clear = {k:np.flatnonzero(gaps(commands+v)>0).tolist() for k,v in shifts.items()}
            cases.append(dict(limit_um=limit, angle_urad=float(angle*1e6), clear_indices=clear))
    return dict(schema="daedalus.workcell_yaw_components.v1", source_sha256=ref["source_sha256"],
                visual_sha256=digest, collision_sha256=ref["collision_sha256"], diameter_mm=19.96,
                matches_web_400=digest==ref["visual_sha256"], reference_index=index, cases=cases,
                scope="Each local control varies one attribute of the finite yaw chord while fixing the "
                      "other at the farthest command. Both controls are nonrigid diagnostics.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
