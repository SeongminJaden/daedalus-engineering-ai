"""Measure diagonal orientation with a separate tray datum and a shared circular bias sweep."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_marker_pair import estimate
from scripts.workcell_radial_pair import CHECK, ORIGIN, RADIUS, ROOT, alternate, centres, fit, inputs, invert


def sweep(slack, normals, radius):
    """Worst shared direction at a fixed radius. Contact counts as blocked."""
    if radius <= 0 or not np.allclose(np.linalg.norm(normals, axis=1), 1, atol=1e-12, rtol=0):
        raise ValueError("Expected positive radius and unit normals")
    threshold = slack - 1e-9
    rows, faces = np.where(np.abs(threshold) <= radius)
    half = np.arccos(threshold[rows, faces] / radius)
    angles = np.arctan2(normals[faces, 1], normals[faces, 0])
    # Each blocked arc includes its endpoints, so a maximum occurs at a boundary.
    theta = np.r_[0., angles-half, angles+half]
    biases = radius*np.column_stack((np.cos(theta), np.sin(theta)))
    clear = np.ones((len(slack), len(theta)), dtype=bool)
    projections = normals @ biases.T
    for j, margins in enumerate(threshold):
        clear[j] = np.all(projections < margins[:, None]-1e-13, axis=0)
    counts = clear.sum(axis=0)
    worst = counts.argmin()
    return dict(radius_um=radius, worst_clear=int(counts[worst]), bias_xz_um=biases[worst].tolist(),
                guaranteed_clear=int((slack.min(axis=1)>radius+1e-9).sum()))


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    markers = np.stack((CHECK, ORIGIN + [.62 * RADIUS, 0.]))
    observed = invert(alternate(centres(visual, keys)), fit(markers, alternate(markers)))
    trays = []
    for group in np.unique(groups):
        tray = np.flatnonzero(groups == group)
        center = nominal[tray].mean(axis=0)
        slacks = []
        for j in tray[[1, 3, 4, 5, 7]]:
            for pair in (tray[[0,8]], tray[[2,6]]):
                command = center + estimate(nominal[pair], observed[pair], nominal[j]) - estimate(
                    nominal[pair], observed[pair], center)
                slacks.append((support - (command-axes[j]) @ normals.T - .00998)*1e6)
        slack = np.asarray(slacks)
        trays.append(dict(tray=str(group), exact_center_gaps_um=slack.min(axis=1).tolist(),
                          sweeps=[sweep(slack, normals, r) for r in (5,10,15,20)]))
    return dict(schema="daedalus.workcell_tray_bias.v1", visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], collision_sha256=ref["collision_sha256"],
                source_sha256=ref["source_sha256"], trays=trays, diameter_mm=19.96,
                scope="Independent synthetic center per tray. Both diagonal rotations retained in marker-swap "
                      "order. One common bias direction per tray at each fixed radius. Contact tolerance 1e-9 um.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
