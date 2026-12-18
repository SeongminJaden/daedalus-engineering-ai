"""Compare a single frame check with independent checks enclosing the tray commands."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_frame import DATUM, ROOT, centres, diagnose, estimate, inputs

CORNERS = np.array([[-.1,-.8], [-.1,-.4], [1.,-.8], [1.,-.4]])


def envelope(points, transform):
    if np.any(points < CORNERS.min(axis=0)) or np.any(points > CORNERS.max(axis=0)):
        raise ValueError("Commands outside the check rectangle")
    def residual(x):
        return np.linalg.norm(transform(x)-x, axis=-1)*1e6
    values = residual(points)
    checks = residual(CORNERS)
    if values.max() > checks.max()+1e-8:
        raise ValueError("Residual exceeds affine bound")
    return dict(single_um=float(residual(DATUM[2])), corners_um=checks.tolist(),
                maximum_um=float(values.max()), maximum_index=int(values.argmax()),
                farthest_um=float(values[np.linalg.norm(points-DATUM[0],axis=1).argmax()]))


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    theta = .00025
    turn = np.array([[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]])
    def camera(x):
        return x @ turn + [30e-6, -20e-6]
    def faulty(x):
        markers = camera(DATUM[:2])
        markers[1,1] += 30e-6
        return estimate(markers, DATUM[:2], camera(x))
    def blind(x):
        return (x-DATUM[2]) @ turn + DATUM[2]

    indices = [j for g in np.unique(groups) for j in np.flatnonzero(groups==g)[[1,3,4,5,7]]]
    def evaluate(raw):
        visible = centres(raw, keys)
        commands = np.vstack([diagnose(nominal,visible,np.flatnonzero(groups==groups[j]),j)[0] for j in indices])
        def gaps(p):
            return ((support-(p-np.repeat(axes[indices],2,axis=0)) @ normals.T).min(axis=1)-.00998)*1e6
        initial = gaps(commands)
        def check(transform):
            changed = gaps(transform(commands))
            return dict(**envelope(commands, transform), largest_gap_change_um=float(np.abs(changed-initial).max()),
                        sign_changes=int(((initial>0)!=(changed>0)).sum()))
        return dict(perturbed_marker=check(faulty), rotation_about_check=check(blind))
    return dict(schema="daedalus.workcell_check_layout.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest==ref["visual_sha256"], corners_xz_m=CORNERS.tolist(),
                single_xz_m=DATUM[2].tolist(), targets=[keys[j] for j in indices], diagonals=[[0,8],[2,6]],
                source=evaluate(source), visual=evaluate(visual),
                scope="Ideal synthetic check readings. Replay a 30 micrometre marker perturbation and a separate "
                      "0.25 mrad residual rotation about the single check. The rectangle bounds affine frame "
                      "error at enclosed commands only. It cannot bound pre-existing geometry errors.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
