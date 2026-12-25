"""Compare translation estimators with a misidentified synthetic metric anchor."""
import json

import numpy as np

from scripts.audit_app_camera_calibration import camera, digest, project, shift_world_frame, triangulate
from scripts.audit_app_metric_anchors import align_translation


def robust_translation(reconstructed, reference):
    a, b = np.asarray(reconstructed, float), np.asarray(reference, float)
    align_translation(a, b)  # Enforce the same shape and finite-value contract.
    return np.median(b-a, axis=0)


def audit():
    anchors = np.array([[x, y, 0.] for x in (-.05, .05) for y in (-.03, .03)])
    heldout = np.array([[x, y, z] for x in (-.03, .03) for y in (-.02, .02) for z in (.01, .025)])
    cams = [camera(c, [0., 0., .01]) for c in ((-.25, -.6, .5), (.25, -.6, .5))]
    shifted = shift_world_frame(cams, [.01, 0., 0.])
    def reconstruct(points):
        return np.array([triangulate(shifted, [project(c, p) for c in cams]) for p in points])
    rebuilt, test = reconstruct(anchors), reconstruct(heldout)
    wrong = rebuilt.copy()
    wrong[0, 0] += .04  # One incorrect correspondence, not a camera perturbation.
    results = {}
    for name, data in (("clean", rebuilt), ("one_bad_anchor", wrong)):
        results[name] = {}
        for method, fit in (("mean", align_translation), ("coordinate_median", robust_translation)):
            offset = fit(data, anchors)
            residuals = np.linalg.norm(data+offset-anchors, axis=1)*1000
            errors = np.linalg.norm(test+offset-heldout, axis=1)*1000
            results[name][method] = dict(correction_mm=(offset*1000).tolist(),
                                        anchor_residuals_mm=residuals.tolist(),
                                        heldout_max_mm=float(errors.max()))
    return dict(schema="daedalus.app_anchor_outliers.v1",
                source_sha256=digest(dict(anchors_m=anchors.tolist(), heldout_m=heldout.tolist(), cameras=cams)),
                calibration_sha256=digest(shifted), bad_anchor_index=0, corruption_mm=[40, 0, 0],
                results=results, scope="Synthetic translation-only alignment with one incorrect anchor. "
                "Coordinate median is not a rotation estimator or a guarantee under arbitrary outliers.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
