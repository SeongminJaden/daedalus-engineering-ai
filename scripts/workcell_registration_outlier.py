"""Challenge the leave-one-out workcell fit with one corrupted flange observation."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_axis_registration import inputs, rigid
from scripts.workcell_flange_centers import bushing_name, circle, load

CUTOFF_M = .00025
DIRECTIONS = ((1, 0), (-1, 0), (0, 1), (0, -1))


def fit(nominal, observed, target):
    visible = np.delete(np.arange(len(nominal)), target)
    a, b = nominal[visible], observed[visible]
    rotation, shift = rigid(a, b)
    initial = nominal[target] @ rotation + shift
    residual = np.linalg.norm(a @ rotation + shift - b, axis=1)
    worst = int(residual.argmax())
    if residual[worst] <= CUTOFF_M:
        return initial, initial, None
    keep = np.arange(len(a)) != worst
    rotation, shift = rigid(a[keep], b[keep])
    return initial, nominal[target] @ rotation + shift, int(visible[worst])


def challenge(nominal, observed, axes, normals, support, amplitude_um):
    trials = [(None, (0, 0))] if amplitude_um == 0 else [
        (i, d) for i in range(len(nominal)) for d in DIRECTIONS]
    removed = correct = exposed = 0
    results = []
    for i, direction in trials:
        measured = observed.copy()
        if i is not None:
            measured[i] += np.array(direction)*amplitude_um*1e-6
        predictions = []
        for j in range(len(nominal)):
            initial, revised, dropped = fit(nominal, measured, j)
            predictions.append([initial, revised])
            exposed += int(i is not None and i != j)
            removed += int(dropped is not None)
            correct += int(dropped is not None and dropped == i)
        gaps = (support - (np.asarray(predictions)-axes[:, None]) @ normals.T).min(axis=2) - .00998
        results.append(gaps)
    values = np.asarray(results)
    def metrics(gaps):
        clear = gaps > 0
        return dict(clear=int(clear.sum()), all_clear_trials=int(clear.all(axis=1).sum()),
                    worst_clear_count=int(clear.sum(axis=1).min()), min_gap_um=float(gaps.min()*1e6))
    return dict(offset_um=amplitude_um, trials=len(trials), commands=len(trials)*len(nominal),
                exposed=exposed, discarded=removed, discarded_corrupt=correct,
                original=metrics(values[:, :, 0]), filtered=metrics(values[:, :, 1]))


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, _, axes, normals, support = inputs(visual, candidate=candidate)
    meshes = {bushing_name(m):m for m in load(visual).dump()}
    centers = np.array([circle(meshes[n].vertices[:, [0, 2]])[0] for n in keys])
    return dict(schema="daedalus.workcell_registration_outlier.v1", visual_sha256=digest,
                matches_web_400=digest==ref["visual_sha256"], collision_sha256=ref["collision_sha256"],
                source_sha256=ref["source_sha256"], diameter_mm=19.96,
                residual_cutoff_um=CUTOFF_M*1e6, directions_xz=DIRECTIONS,
                cases=[challenge(nominal, centers, axes, normals, support, size) for size in (0,100,250,800)],
                scope="Synthetic single-centre offsets on a rigid workcell. Each target excludes its own observation. "
                      "The filter removes at most one visible site before refitting.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
