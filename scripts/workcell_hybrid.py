"""Estimate tray rotation from neighbours and common translation from reference sites."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_axis_registration import rigid
from scripts.workcell_tray_motion import ROOT, centres, inputs


def predict(nominal, measured, tray, j):
    visible = np.arange(len(tray)) != j
    near = tray & visible
    pivot = nominal[tray].mean(axis=0)
    rotation, shift = rigid(nominal[near], measured[near])
    rotated = pivot + (nominal[j]-pivot) @ rotation
    return dict(neighbours=nominal[j] @ rotation + shift,
                global_shift=rotated + (measured[visible]-nominal[visible]).mean(axis=0),
                external_shift=rotated + (measured[~tray]-nominal[~tray]).mean(axis=0))


def profile(nominal, observed, groups, axes, normals, support, angle_mrad, drift_um):
    c, s = np.cos(angle_mrad*.001), np.sin(angle_mrad*.001)
    rotation = np.array([[c, s], [-s, c]])
    drift = np.array([drift_um*1e-6, 0.])
    gaps = {}
    for j, group in enumerate(groups):
        tray = groups == group
        pivot = nominal[tray].mean(axis=0)
        measured = observed.copy()
        measured[tray] = (observed[tray]-pivot) @ rotation + pivot + drift
        for method, command in predict(nominal, measured, tray, j).items():
            local = (command-pivot-drift) @ rotation.T + pivot
            gap = (support-(local-axes[j]) @ normals.T).min() - .00998
            gaps.setdefault(method, []).append(float(gap*1e6))
    return {k: dict(clear=sum(x > 0 for x in values), minimum_um=min(values),
                    blocked_indices=[i for i, x in enumerate(values) if x <= 0]) for k, values in gaps.items()}


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    pair = [centres(raw, keys) for raw in (source, visual)]
    cases = []
    for angle, drift in [(a, 0) for a in (0, -.1, .1, -.25, .25, -.5, .5)] + [(.25, -30), (.25, 30)]:
        rows = [profile(nominal, x, groups, axes, normals, support, angle, drift) for x in pair]
        cases.append(dict(angle_mrad=angle, drift_x_um=drift, source=rows[0], visual=rows[1]))
    return dict(schema="daedalus.workcell_hybrid.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96, site_order=keys,
                cases=cases, scope="Each target tray moves independently about its nominal pivot. Estimate "
                "rotation from eight neighbours and translation from all 35 visible or 27 external sites. "
                "The neighbour control fits both from eight sites. Simulation only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
