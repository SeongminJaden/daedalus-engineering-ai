"""Separate common observation bias from rigid tray translation with a fixed datum."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_diagonal_check import ROOT, centres, diagnose, inputs


def correct(commands, datum_reading, datum_reference):
    return commands - (datum_reading-datum_reference)


def evaluate(nominal, observed, groups, axes, normals, support, bias_um, drift_um):
    bias = np.array([bias_um*1e-6, 0.])
    drift = np.array([drift_um*1e-6, 0.])
    reference = np.array([.05, -.5])
    gaps = {"raw": [], "fixed_datum": [], "moving_datum": []}
    for group in np.unique(groups):
        tray = np.flatnonzero(groups == group)
        measured = observed + bias
        measured[tray] += drift
        for j in tray[[1,3,4,5,7]]:
            commands, _, _ = diagnose(nominal, measured, tray, j)
            for method, pair in (("raw", commands),
                                 ("fixed_datum", correct(commands, reference+bias, reference)),
                                 ("moving_datum", correct(commands, reference+bias+drift, reference))):
                # The collision axes translate with the tray. Observation bias does not move them.
                values = (support - (pair-(axes[j]+drift)) @ normals.T).min(axis=1)-.00998
                gaps[method].append(values*1e6)

    def summary(rows):
        pair = np.array(rows)
        worst = pair.min(axis=1)
        return dict(clear_commands=int((pair > 0).sum()), both_clear=int((worst > 0).sum()),
                    robust_at_5um=int((worst > 5).sum()), minimum_um=float(worst.min()),
                    pair_gaps_um=pair.tolist())
    return {key: summary(rows) for key, rows in gaps.items()}


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = centres((ROOT/"complex-workcell-001.glb").read_bytes(), keys)
    measured = centres(visual, keys)
    results = []
    for bias, drift in ((0,0), (30,0), (0,30), (30,30), (30,-30)):
        a, b = [evaluate(nominal, x, groups, axes, normals, support, bias, drift) for x in (source, measured)]
        results.append(dict(bias_x_um=bias, drift_x_um=drift, source=a, visual=b))
    return dict(schema="daedalus.workcell_datum.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96,
                targets=[keys[i] for g in np.unique(groups) for i in np.flatnonzero(groups==g)[[1,3,4,5,7]]],
                marker_diagonals=[[0,8],[2,6]], cases=results,
                scope="Synthetic translations along X. A fixed reference shares sensor bias. The negative control "
                      "uses a moving reference as if fixed. Robust counts require both gaps above 5 micrometres "
                      "for an additional bounded planar command error. No physical datum measurements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
