"""Fit one radial coefficient and test a second radius withheld from calibration."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_radial import CHECK, ORIGIN, RADIUS, ROOT, centres, diagnose, distort, inputs

WITNESS = ORIGIN + [.85*RADIUS, 0.]


def project(points, amplitude, extra):
    u2 = np.sum((points-ORIGIN)**2, axis=-1, keepdims=True)/RADIUS**2
    return distort(points, amplitude + extra*(u2-1/3))


def recover(readings, calibration):
    amplitude = float((calibration-CHECK)[0]*1e6)
    if not np.isfinite(amplitude) or abs(amplitude) > 100:
        raise ValueError("Calibration outside the bounded study")
    x = readings.copy()
    for _ in range(6):
        x += readings-distort(x, amplitude)
    if not np.allclose(distort(x, amplitude), readings, atol=1e-13, rtol=0):
        raise ValueError("Radial inverse did not converge")
    return x


def study(visual, *, candidate=False):
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    indices = [j for g in np.unique(groups) for j in np.flatnonzero(groups==g)[[1,3,4,5,7]]]
    def gaps(readings):
        commands = np.vstack([diagnose(nominal,readings,np.flatnonzero(groups==groups[j]),j)[0] for j in indices])
        return ((support-(commands-np.repeat(axes[indices],2,axis=0)) @ normals.T).min(axis=1)-.00998)*1e6

    def evaluate(raw):
        obs = centres(raw, keys)
        base = gaps(obs)
        cases = []
        for amplitude, extra in [(40.,0.), (-40.,0.), (40.,100.), (40.,-100.)]:
            calibration = project(CHECK, amplitude, extra)
            def corrected(points):
                return recover(project(points, amplitude, extra), calibration)
            values = gaps(corrected(obs))
            cases.append(dict(amplitude_um=amplitude, extra_coefficient_um=extra,
                              fitted_um=float((calibration-CHECK)[0]*1e6),
                              calibration_error_um=float(np.linalg.norm(corrected(CHECK)-CHECK)*1e6),
                              independent_error_um=float(np.linalg.norm(corrected(WITNESS)-WITNESS)*1e6),
                              maximum_gap_change_um=float(np.abs(values-base).max()),
                              clear=int(sum(values>0)), lost=np.flatnonzero((base>0)&(values<=0)).tolist(),
                              gained=np.flatnonzero((base<=0)&(values>0)).tolist()))
        return cases

    return dict(schema="daedalus.workcell_radial_fit.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest==ref["visual_sha256"], diameter_mm=19.96,
                targets=[keys[j] for j in indices], diagonals=[[0,8],[2,6]],
                calibration_xz_m=CHECK.tolist(), independent_xz_m=WITNESS.tolist(),
                source=evaluate(source), visual=evaluate(visual),
                scope="Synthetic cubic inverse fitted at normalized radius 1/sqrt(3). The extra radial term "
                      "vanishes at the fit radius. The check at 0.85 is excluded from estimation. "
                      "Clearance comparisons use the same geometry without injected distortion.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate), indent=2, allow_nan=False))
