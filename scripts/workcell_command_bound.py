"""Propagate corrected marker disks through centered commands and chord translations."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_diagonal_policy import ORIGIN, ROOT, envelope, registration
from scripts.workcell_edge_interval import measure, select


def projection(lever, normals, span, error):
    """Exact support of command motion about the fixed tray center, in micrometers."""
    if not np.isfinite([span, error]).all() or error < 0 or span <= 2*error:
        raise ValueError("Unresolved marker direction")
    angle = np.arcsin(2*error/span)
    chord = 2*np.linalg.norm(lever)*np.sin(angle/2)
    if chord == 0:
        return np.zeros(len(normals))
    return envelope(lever, normals, chord)


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    cases = []
    for name, data in (("source",raw), ("visual",visual)):
        frame = registration(data, candidate or name=="source")
        observed = select(raw,data,selector=measure)
        axes = (frame.axes-ORIGIN)*1e6
        radial = axes[np.linalg.norm(axes,axis=1).argmax()]
        shift = envelope(radial,frame.normals,5.)
        for error in (0,1,5,10,20,50):
            trays = {}
            i = 0
            for group, center, _, commands in frame.trays:
                spans = observed[str(group)]["diagonal_um"]
                gaps = []
                for j, command in enumerate(commands):
                    lever = (command-center)*1e6
                    motion = projection(lever,frame.normals,spans[j%2],error)
                    gaps.append(float((frame.slack[i]-shift-motion).min()))
                    i += 1
                trays[str(group)] = np.reshape(gaps,(5,2)).tolist()
            if i != len(frame.slack):
                raise ValueError("Unpaired tray commands")
            passed = (np.array(list(trays.values()))>0).sum(axis=2)
            cases.append(dict(scene=name,error_um=error,both=int((passed==2).sum()),
                              conflict=int((passed==1).sum()),neither=int((passed==0).sum()),
                              margins_um=trays))
    return dict(schema="daedalus.workcell_command_bound.v1",source_sha256=frame.ref["source_sha256"],
                visual_sha256=frame.digest,collision_sha256=frame.ref["collision_sha256"],
                matches_web_400=frame.digest==frame.ref["visual_sha256"], diameter_mm=19.96,
                limit_um=5, cases=cases,scope="Independent corrected marker disks and bidirectional "
                "reference chord. Fixed tray center cancels marker midpoint motion. Each row pairs "
                "diagonals 0-8 and 2-6. Per-target minima need not occur simultaneously.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
