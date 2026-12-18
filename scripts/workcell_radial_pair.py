"""Fit two radial coefficients from noisy markers and check an independent third radius."""
import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.workcell_radial_fit import CHECK, ORIGIN, RADIUS, ROOT, WITNESS, centres, diagnose, inputs, project

VALIDATION = ORIGIN + [.25*RADIUS, 0.]


def fit(markers, readings):
    u = (markers[:, 0]-ORIGIN[0])/RADIUS
    weight = 1.5*np.sqrt(3)*u*(1-u*u)
    matrix = np.column_stack((weight, weight*(u*u-1/3)))
    if np.linalg.matrix_rank(matrix) != 2:
        raise ValueError("Two distinct informative radii required")
    return np.linalg.solve(matrix, (readings[:, 0]-markers[:, 0])*1e6)


def invert(readings, coefficients):
    points = readings.copy()
    for _ in range(8):
        points += readings-project(points, *coefficients)
    if not np.allclose(project(points, *coefficients), readings, atol=1e-13, rtol=0):
        raise ValueError("Unresolved radial inverse")
    return points


def alternate(points):
    """A seventh-degree profile outside the two-coefficient calibration family."""
    u2 = np.sum((points-ORIGIN)**2, axis=-1, keepdims=True)/RADIUS**2
    return project(points, -40.+100.*u2**2, -100.)


def study(visual, *, candidate=False, challenge=False):
    forward = alternate if challenge else lambda x: project(x, 40., 100.)
    ref, digest, keys, nominal, _, groups, axes, normals, support = inputs(visual, candidate=candidate)
    source = (ROOT/"complex-workcell-001.glb").read_bytes()
    pair = [centres(raw, keys) for raw in (source, visual)]
    indices = [j for g in np.unique(groups) for j in np.flatnonzero(groups==g)[[1,3,4,5,7]]]
    def gaps(readings):
        commands = np.vstack([diagnose(nominal, readings, np.flatnonzero(groups==groups[j]), j)[0] for j in indices])
        return ((support-(commands-np.repeat(axes[indices],2,axis=0)) @ normals.T).min(axis=1)-.00998)*1e6
    base = [gaps(x) for x in pair]
    def evaluate(obs, initial, coefficients):
        values = gaps(invert(forward(obs), coefficients))
        return dict(clear=int((values>0).sum()), lost=np.flatnonzero((initial>0)&(values<=0)).tolist(),
                    gained=np.flatnonzero((initial<=0)&(values>0)).tolist(),
                    maximum_gap_change_um=float(np.abs(values-initial).max()))

    cases = []
    for second in (WITNESS, ORIGIN+[.62*RADIUS,0.]):
        markers = np.stack((CHECK, second))
        for errors in product((-5.,0.,5.), repeat=2):
            measured = forward(markers)
            measured[:,0] += np.array(errors)*1e-6
            coefficients = fit(markers, measured)
            witness = invert(forward(VALIDATION), coefficients)
            a,b = [evaluate(x,y,coefficients) for x,y in zip(pair,base,strict=True)]
            cases.append(dict(second_radius=float((second-ORIGIN)[0]/RADIUS), errors_um=errors,
                              coefficients_um=coefficients.tolist(), source=a, visual=b,
                              validation_error_um=float(np.linalg.norm(witness-VALIDATION)*1e6)))
            if challenge:
                readings = forward(VALIDATION) + np.array([[-5.,0.],[0.,0.],[5.,0.]])*1e-6
                residuals = (invert(readings, coefficients)-VALIDATION)*1e6
                cases[-1]["validation_residuals_um"] = residuals[:,0].tolist()
    report = dict(schema="daedalus.workcell_radial_pair.v1", source_sha256=ref["source_sha256"],
                collision_sha256=ref["collision_sha256"], visual_sha256=digest,
                matches_web_400=digest==ref["visual_sha256"], diameter_mm=19.96,
                targets=[keys[j] for j in indices], diagonals=[[0,8],[2,6]], truth_um=[40.,100.],
                first_radius=1/np.sqrt(3), validation_radius=.25, cases=cases,
                scope="Synthetic two-coefficient fit. Each calibration marker has three discrete radial errors. "
                      "Independent validation marker is exact. The grid does not certify continuous noise bounds.")


    if challenge:
        report.update(schema="daedalus.workcell_radial_validation.v1", truth_um=[-40.,-100.,100.],
                      validation_noise_um=[-5.,0.,5.],
                      scope="Synthetic amplitude A+B(u²−1/3)+Cu⁴. Fit only A and B. Independently perturb "
                            "the validation marker before inverting the fitted model. The three validation "
                            "readings per fit are diagnostic and never used to set coefficients.")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual", type=Path)
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--challenge", action="store_true", help="Use a seventh-degree profile and noisy check")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(), candidate=args.candidate, challenge=args.challenge), indent=2, allow_nan=False))
