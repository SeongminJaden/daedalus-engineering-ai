"""Worst-case diagonal classification over a disk of independent reference readings."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_reference_check import ROOT, centres, diagnose, inputs, verify_envelope


def extremes(points, radius):
    """Min and max of the farther distance to two points over a disk centred at zero."""
    if not np.isfinite(radius) or radius < 0 or not np.isfinite(points).all():
        raise ValueError("Expected finite observations and nonnegative radius")
    a, b = points
    mid = (a+b)/2
    candidates = [np.zeros(2)]
    if np.linalg.norm(mid) <= radius:
        candidates.append(mid)
    # With one active distance the boundary optimum points toward that command.
    for point in points:
        norm = np.linalg.norm(point)
        if norm > 0:
            candidates.append(radius*point/norm)
    # Equal active distances put the optimum on the perpendicular bisector.
    length = np.linalg.norm(a-b)
    if length > 0:
        normal = (a-b)/length
        foot = normal*(normal@mid)
        if foot@foot <= radius**2:
            tangent = np.array([-normal[1], normal[0]])*np.sqrt(radius**2-foot@foot)
            candidates.extend((foot+tangent, foot-tangent))
    distances = np.linalg.norm(np.array(candidates)[:, None]-points, axis=2).max(axis=1)
    return float(distances.min()), float(np.linalg.norm(points, axis=1).max()+radius)


def evaluate(keys, nominal, observed, groups):
    records = []
    for group in np.unique(groups):
        tray = np.flatnonzero(groups == group)
        for j in tray[[1, 3, 4, 5, 7]]:
            commands, _, _ = diagnose(nominal, observed, tray, j)
            records.append((keys[j], (commands-nominal[j])*1e6))
    results = []
    for radius in (0, 2, 5, 10, 15):
        labels = dict(always_clear=[], always_blocked=[], unresolved=[])
        for key, points in records:
            low, high = extremes(points, radius)
            label = "always_clear" if high+radius < 16 else "always_blocked" if low-radius > 21 else "unresolved"
            labels[label].append(key)
        results.append(dict(radius_um=radius, **labels))
    return results


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    original = centres((ROOT/"complex-workcell-001.glb").read_bytes(), keys)
    def score(observed):
        return evaluate(keys, nominal, observed, groups)
    return dict(schema="daedalus.workcell_reference_disk.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96,
                envelope=verify_envelope(nominal, axes, normals, support),
                source=score(original), visual=score(centres(visual, keys)), shared_shift=score(original+[30e-6,0]),
                scope="The synthetic reference can lie anywhere within the stated radius of the nominal target. "
                      "The classifier uses the same uncertainty radius around each reading. Always blocked means "
                      "at least one command is flagged for every reading. Unresolved includes reading-dependent labels.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
