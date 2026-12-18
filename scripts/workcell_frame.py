"""Recover a rigid planar observation frame from two fixed fiducials and check a third."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_datum import ROOT, centres, diagnose, inputs
from scripts.workcell_marker_pair import estimate

DATUM = np.array([[-.1, -.5], [.5, -.5], [.2, -.1]])


def profile(nominal, observed, groups, axes, normals, support, angle_mrad, error_um):
    c, s = np.cos(angle_mrad*.001), np.sin(angle_mrad*.001)
    turn = np.array([[c, s], [-s, c]])
    shift = np.array([30., -20.])*1e-6
    measured = DATUM @ turn + shift
    measured[1, 1] += error_um*1e-6
    def recover(points):
        return estimate(measured[:2], DATUM[:2], points)

    readings = observed @ turn + shift
    methods = dict(original=observed, uncorrected=readings,
                   translation_only=readings-measured[0]+DATUM[0], two_point=recover(readings))
    result = {}
    for name, observations in methods.items():
        values = []
        for group in np.unique(groups):
            tray = np.flatnonzero(groups == group)
            for j in tray[[1,3,4,5,7]]:
                commands, _, _ = diagnose(nominal, observations, tray, j)
                values.extend(((support-(commands-axes[j]) @ normals.T).min(axis=1)-.00998)*1e6)
        gaps = np.array(values)
        if name == "original":
            original = gaps
        result[name] = dict(clear=int(sum(gaps > 0)), minimum_um=float(gaps.min()),
                            max_gap_change_um=float(np.abs(gaps-original).max()),
                            sign_changes=int(np.count_nonzero((gaps > 0) != (original > 0))))
    return dict(third_datum_error_um=float(np.linalg.norm(recover(measured[2])-DATUM[2])*1e6),
                fit_marker_error_um=float(np.linalg.norm(recover(measured[:2])-DATUM[:2],axis=1).max()*1e6),
                methods=result)


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    pair = [centres(raw, keys) for raw in ((ROOT/"complex-workcell-001.glb").read_bytes(), visual)]
    cases = []
    for angle, error in ((0., 0.), (-.25, 0.), (.25, 0.), (.25, 5.), (.25, 30.)):
        a, b = [profile(nominal, obs, groups, axes, normals, support, angle, error) for obs in pair]
        cases.append(dict(angle_mrad=angle, second_datum_z_error_um=error, source=a, visual=b))
    return dict(schema="daedalus.workcell_frame.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest == ref["visual_sha256"], diameter_mm=19.96,
                translation_xz_um=[30, -20], fixed_datums_xz_m=DATUM.tolist(), cases=cases,
                scope="Synthetic planar observation frame. The first two fixed markers define the inverse rigid "
                      "transform. The third is withheld. Score 40 diagonal commands against unmoved bores. "
                      "No camera intrinsics, lens distortion or physical calibration measurements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
