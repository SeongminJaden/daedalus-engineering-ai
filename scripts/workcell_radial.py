"""Residual planar radial distortion after fitting a common scale at the four corners."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_check_layout import CORNERS, ROOT, centres, diagnose, inputs

ORIGIN = CORNERS.mean(axis=0)
RADIUS = np.linalg.norm(CORNERS[0]-ORIGIN)
CHECK = ORIGIN+[RADIUS/np.sqrt(3.), 0.]


def distort(points, peak_um):
    delta = points-ORIGIN
    radius2 = np.sum(delta**2, axis=-1, keepdims=True)/RADIUS**2
    return points + peak_um*1e-6*1.5*np.sqrt(3.)*(1-radius2)*delta/RADIUS


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    indices = [j for g in np.unique(groups) for j in np.flatnonzero(groups==g)[[1,3,4,5,7]]]
    def commands(readings):
        return np.vstack([diagnose(nominal, readings, np.flatnonzero(groups==groups[j]), j)[0] for j in indices])
    def gaps(p):
        return ((support-(p-np.repeat(axes[indices],2,axis=0)) @ normals.T).min(axis=1)-.00998)*1e6

    def evaluate(raw):
        observations = centres(raw, keys)
        initial = commands(observations)
        base = gaps(initial)
        rows = []
        for peak in (0., 10., 20., 40., -40.):
            result = commands(distort(observations, peak))
            changed = gaps(result)
            displacement = np.linalg.norm(result-initial, axis=1)*1e6
            rows.append(dict(peak_um=peak, maximum_corner_error_um=float(np.linalg.norm(
                distort(CORNERS, peak)-CORNERS, axis=1).max()*1e6),
                centre_error_um=float(np.linalg.norm(distort(ORIGIN, peak)-ORIGIN)*1e6),
                interior_error_um=float(np.linalg.norm(distort(CHECK, peak)-CHECK)*1e6),
                maximum_command_change_um=float(displacement.max()), clear=int(sum(changed>0)),
                lost_indices=np.flatnonzero((base>0)&(changed<=0)).tolist(),
                gained_indices=np.flatnonzero((base<=0)&(changed>0)).tolist(),
                minimum_gap_um=float(changed.min())))
        return rows

    return dict(schema="daedalus.workcell_radial.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96,
                corners_xz_m=CORNERS.tolist(), centre_xz_m=ORIGIN.tolist(), interior_xz_m=CHECK.tolist(),
                targets=[keys[j] for j in indices], diagonals=[[0,8],[2,6]],
                source=evaluate(source), visual=evaluate(visual),
                scope="Synthetic radial residual on observed flange centres before diagonal registration. "
                      "Corner and centre errors vanish by construction. The off-axis check is specific to this "
                      "model. No lens measurements or changes to collision geometry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
