"""Compare registration under identical synthetic offsets anchored to fixed bore axes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_frame_yaw import ORIGIN, ROOT, registration, rotate
from scripts.workcell_yaw_components import fields


def study(visual, *, candidate=False):
    frame = registration(visual, candidate)
    ref, digest, axes = frame.ref, frame.digest, frame.axes
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    original = registration(raw, True)
    if original.digest != ref["source_sha256"] or not np.array_equal(axes, original.axes):
        raise ValueError("Unmatched source or collision axes")
    radii = np.linalg.norm(axes-ORIGIN, axis=1)
    index = int(radii.argmax())
    cases = []
    for distance in (5, 10, 15, 20):
        for sign in (-1, 1):
            angle = sign*2*np.arcsin(distance*1e-6/(2*radii[index]))
            comparisons = {}
            for name, shift in fields(rotate(axes, angle)-axes, index).items():
                a, b = (frame.gaps(points+shift) for points in (original.commands, frame.commands))
                comparisons[name] = dict(source_clear=int((a>0).sum()), visual_clear=int((b>0).sum()),
                                         lost=np.flatnonzero((a>0)&(b<=0)).tolist(),
                                         gained=np.flatnonzero((a<=0)&(b>0)).tolist(),
                                         min_gap_change_um=float((b-a).min()))
            cases.append(dict(limit_um=distance, angle_urad=float(angle*1e6), comparisons=comparisons))
    return dict(schema="daedalus.workcell_paired_yaw.v1", source_sha256=original.digest,
                visual_sha256=digest, collision_sha256=ref["collision_sha256"], diameter_mm=19.96,
                matches_web_400=digest==ref["visual_sha256"], reference_index=index, cases=cases,
                axes_sha256=sha256(axes.astype("<f8").tobytes()).hexdigest(),
                scope="Offsets evaluated at ordered collision axes and added identically to both command sets. "
                      "Axes are evaluation inputs only. Loss and gain compare visual against source.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
