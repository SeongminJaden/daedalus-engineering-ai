"""Bound diagonal predictions against a separate position reference with finite accuracy."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_diagonal_check import ROOT, centres, diagnose, inputs


def classify(commands, reference, uncertainty_um):
    if not np.isfinite(uncertainty_um) or uncertainty_um < 0:
        raise ValueError("Expected finite nonnegative uncertainty")
    distance = float(np.linalg.norm(commands-reference, axis=1).max()*1e6)
    if not np.isfinite(distance):
        raise ValueError("Nonfinite command or reference")
    if distance+uncertainty_um < 16:
        return "both_clear"
    if distance-uncertainty_um > 21:
        return "either_blocked"
    return "inconclusive"


def verify_envelope(nominal, axes, normals, support):
    # Validate rounded design bounds independently of the predicted commands.
    offsets = np.linalg.norm(nominal-axes, axis=1).max()
    vertices = np.array([np.linalg.solve(normals[[i-1,i]], support[[i-1,i]]) for i in range(len(normals))])
    inner = (support.min()-offsets-.00998)*1e6
    outer = (np.linalg.norm(vertices, axis=1).max()+offsets-.00998)*1e6
    if not (inner > 16 and outer < 21):
        raise ValueError("Collision layer outside assumed design envelope")
    return dict(inner_um=float(inner), outer_um=float(outer))


def evaluate(keys, nominal, observed, groups, axes, normals, support):
    records = []
    for group in np.unique(groups):
        tray = np.flatnonzero(groups == group)
        for j in tray[[1,3,4,5,7]]:
            commands, _, alarm = diagnose(nominal, observed, tray, j)
            blocked = bool((support - (commands-axes[j]) @ normals.T).min() <= .00998)
            records.append((j, commands, alarm, blocked))
    results = []
    for uncertainty in (0, 2, 5, 10, 15):
        labels = dict(both_clear=[], either_blocked=[], inconclusive=[])
        recovered = []
        for j, commands, alarm, blocked in records:
            label = classify(commands, nominal[j], uncertainty)
            if (label == "both_clear" and blocked) or (label == "either_blocked" and not blocked):
                raise ValueError("Definitive classification contradicted by collision layer")
            labels[label].append(keys[j])
            if label == "either_blocked" and not alarm:
                recovered.append(keys[j])
        results.append(dict(uncertainty_um=uncertainty, **labels, additional_over_diagonal=recovered))
    return results


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    original = centres((ROOT/"complex-workcell-001.glb").read_bytes(), keys)
    def score(observations):
        return evaluate(keys, nominal, observations, groups, axes, normals, support)
    return dict(schema="daedalus.workcell_reference_check.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96,
                envelope=verify_envelope(nominal, axes, normals, support),
                source=score(original), visual=score(centres(visual, keys)), shared_shift=score(original+[30e-6,0]),
                scope="The design position is a synthetic independent reading with a declared uncertainty radius. "
                      "Fixed reference values across radii. No instrument data. A blocked label means at least "
                      "one of two commands interferes. Inconclusive cases remain unclassified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
