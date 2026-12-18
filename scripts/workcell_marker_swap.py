"""Swap one diagonal registration observation at a time with fixed collision axes."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_radial_pair import ROOT, alternate, centres, diagnose, fit, inputs, invert, CHECK, ORIGIN, RADIUS


def components(source, export, start, end):
    """Split displacement into midpoint shift and change of the rotated target offset."""
    shift = (export-source).mean(axis=0)
    turn = (end-export.mean(axis=0)) - (start-source.mean(axis=0))
    return shift, turn


def study(visual, *, candidate=False, decompose=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    markers = np.stack((CHECK, ORIGIN + [.62 * RADIUS, 0.]))
    coefficients = fit(markers, alternate(markers))
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    original, exported = [invert(alternate(centres(raw, keys)), coefficients) for raw in (source, visual)]
    rows = []
    for group in np.unique(groups):
        tray = np.flatnonzero(groups == group)
        for j in tray[[1, 3, 4, 5, 7]]:
            for diagonal, pair in enumerate((tray[[0, 8]], tray[[2, 6]])):
                def gap(position):
                    return float(((support-(position-axes[j]) @ normals.T).min()-.00998)*1e6)
                commands = []
                for mask in ([], [0], [1], [0, 1]):
                    observations = original.copy()
                    observations[pair[mask]] = exported[pair[mask]]
                    command = diagnose(nominal, observations, tray, j)[0][diagonal]
                    commands.append(command)
                gaps = list(map(gap, commands))
                rows.append(dict(target=keys[j], markers=[keys[i] for i in pair], gaps_um=gaps))
                if decompose:
                    start, end = commands[0], commands[-1]
                    shift, turn = components(original[pair], exported[pair], start, end)
                    rows[-1].update(midpoint_xz_um=(shift*1e6).tolist(), rotation_xz_um=(turn*1e6).tolist(),
                                    midpoint_only_gap_um=gap(start+shift), rotation_only_gap_um=gap(start+turn))
    schema = "daedalus.workcell_marker_motion.v1" if decompose else "daedalus.workcell_marker_swap.v1"
    return dict(schema=schema, source_sha256=ref["source_sha256"],
                visual_sha256=digest, collision_sha256=ref["collision_sha256"],
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96,
                coefficients_um=coefficients.tolist(), rows=rows,
                order=["source", "first_export", "second_export", "both_export"],
                scope="Synthetic seventh-degree profile, exact calibration at 1/sqrt(3) and 0.62. "
                      "Only marker observations vary. Nominal targets and collision layer stay fixed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--decompose", action="store_true", help="Isolate midpoint and orientation effects")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate, decompose=args.decompose), indent=2, allow_nan=False))
