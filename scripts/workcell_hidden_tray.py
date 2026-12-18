"""Predict nine hidden pin axes from the other three trays without target observations."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_axis_registration import inputs, rigid


def fold(nominal, observed, groups, target):
    test = groups == target
    train = np.flatnonzero(~test)
    if test.sum() != 9 or len(train) != 27:
        raise ValueError("Expected nine hidden and 27 visible stations")

    def fit(indices):
        rotation, shift = rigid(nominal[indices], observed[indices])
        return nominal[test] @ rotation + shift

    # First row uses every visible site. Each remaining row drops one more centre.
    return np.stack([fit(train)] + [fit(train[train != i]) for i in train])


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, observed, groups, axes, normals, support = inputs(visual, candidate=candidate)
    results = []
    for target in sorted(set(groups)):
        test = groups == target
        commands = fold(nominal, observed, groups, target)
        errors = np.linalg.norm(commands[0]-nominal[test], axis=1)*1e6
        gaps = ((support - (commands-axes[test]) @ normals.T).min(axis=2) - .00998)*1e6
        movement = np.linalg.norm(commands[1:]-commands[0], axis=2)*1e6
        counts = (gaps > 0).sum(axis=1)
        results.append(dict(tray=int(target), clear=int(counts[0]), rms_error_um=float(np.sqrt(np.mean(errors**2))),
                            min_gap_um=float(gaps[0].min()), worst_one_loss=int(counts[1:].min()),
                            best_one_loss=int(counts[1:].max()), always_clear=int((gaps > 0).all(axis=0).sum()),
                            max_command_shift_um=float(movement.max()),
                            hidden_names=[k for k,h in zip(keys,test) if h],
                            nominal_gap_um=gaps[0].tolist(),
                            clear_by_removed_site={keys[i]:int(n) for i,n in zip(np.flatnonzero(~test), counts[1:], strict=True)}))
    return dict(schema="daedalus.workcell_hidden_tray.v1", visual_sha256=digest,
                matches_web_400=digest==ref["visual_sha256"], collision_sha256=ref["collision_sha256"],
                source_sha256=ref["source_sha256"], diameter_mm=19.96, folds=results,
                scope="All nodes verified before masking. Hidden visual centres excluded from fitting. "
                      "A missing observation does not remove collision geometry.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
