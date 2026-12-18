"""Test a marker disagreement alarm without using collision geometry in the decision."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_marker_pair import ROOT, centres, estimate, inputs


def diagnose(nominal, observations, tray, target):
    pairs = [tray[[0, 8]], tray[[2, 6]]]
    if any(target in p for p in pairs):
        raise ValueError("Target must be absent from both diagonals")
    commands = np.array([estimate(nominal[p], observations[p], nominal[target]) for p in pairs])
    separation = float(np.linalg.norm(commands[0]-commands[1])*1e6)
    # Two clear commands within a circular bore cannot be farther apart than its diametral clearance.
    return commands, separation, separation > 40.


def evaluate(keys, nominal, observed, groups, axes, normals, support):
    rows = []
    for group in np.unique(groups):
        tray = np.flatnonzero(groups == group)
        for j in tray[[1, 3, 4, 5, 7]]:
            commands, separation, alarm = diagnose(nominal, observed, tray, j)
            def gap(position):
                return float(((support-(position-axes[j]) @ normals.T).min()-.00998)*1e6)
            gaps = [gap(x) for x in commands]
            rows.append(dict(target=keys[j], separation_um=separation, alarm=alarm,
                             gaps_um=gaps, either_blocked=min(gaps)<=0,
                             mean_command_gap_um=gap(commands.mean(axis=0))))
    return dict(rows=rows, alarms=sum(r["alarm"] for r in rows),
                missed=sum(not r["alarm"] and r["either_blocked"] for r in rows),
                false_alarms=sum(r["alarm"] and not r["either_blocked"] for r in rows),
                mean_blocked=sum(r["mean_command_gap_um"] <= 0 for r in rows))


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    original = centres((ROOT/"complex-workcell-001.glb").read_bytes(), keys)
    measured = centres(visual, keys)
    def score(x):
        return evaluate(keys, nominal, x, groups, axes, normals, support)
    return dict(schema="daedalus.workcell_diagonal_check.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96,
                bore_mm=20., threshold_um=40., source=score(original), visual=score(measured),
                shared_shift_30um_x=score(original+[30e-6, 0.]),
                scope="Synthetic diagonal disagreement alarm for five noncorner targets per tray. "
                      "A positive alarm predicts at least one blocked command. A shared marker offset "
                      "moves only the observations. Collision geometry is used for scoring only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
