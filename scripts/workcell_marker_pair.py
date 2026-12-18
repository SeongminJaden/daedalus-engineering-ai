"""Two-point tray registration with a shared error budget for centre and orientation."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_pivot import ROOT, centres, inputs


def estimate(reference, measured, target):
    a, b = np.diff(reference, axis=0)[0], np.diff(measured, axis=0)[0]
    scale = np.linalg.norm(a)*np.linalg.norm(b)
    if not np.isfinite(scale) or scale <= 0:
        raise ValueError("Distinct finite markers required")
    c, s = a@b/scale, (a[0]*b[1]-a[1]*b[0])/scale
    return measured.mean(axis=0)+(target-reference.mean(axis=0)) @ np.array([[c, s], [-s, c]])


def bound(length, radius, error):
    """Bound command error under two arbitrary marker errors of norm at most error."""
    if not 0 <= 2*error < length or radius < 0:
        raise ValueError("Marker uncertainty must be less than half the baseline")
    cos_half = np.cos(.5*np.arcsin(2*error/length))
    return error*np.hypot(1., 2*radius/(length*cos_half))


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    pair = [centres(raw, keys) for raw in (source, visual)]
    rows = []
    for j, group in enumerate(groups):
        tray = np.flatnonzero(groups == group)
        for corners in ([0, 8], [2, 6]):
            idx = tray[corners]
            if j in idx:
                continue
            markers = nominal[idx]
            length = np.linalg.norm(markers[1]-markers[0])
            radius = np.linalg.norm(nominal[j]-markers.mean(axis=0))
            def gap(position):
                return float(((support - (position-axes[j]) @ normals.T).min() - .00998)*1e6)
            available = gap(nominal[j])
            lo, hi = 0., available
            for _ in range(40):
                mid = (lo+hi)/2
                if bound(length, radius, mid*1e-6)*1e6 < available:
                    lo = mid
                else:
                    hi = mid
            def replay(observed):
                command = estimate(markers, observed[idx], nominal[j])
                error = np.linalg.norm(observed[idx]-markers, axis=1).max()
                return dict(marker_error_um=float(error*1e6), gap_um=gap(command),
                            bound_um=float(bound(length, radius, error)*1e6))
            rows.append(dict(target=keys[j], markers=[keys[k] for k in idx], available_um=available,
                             sufficient_error_um=lo, source=replay(pair[0]), visual=replay(pair[1])))
    return dict(schema="daedalus.workcell_marker_pair.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96, cases=rows,
                scope="Opposite tray corners excluding the target. Two rigid observations without scale fitting. "
                      "The sufficient per-marker bound assumes Euclidean errors around nominal sites and fixed "
                      "collision geometry. Alternative diagonals on one target are dependent.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
