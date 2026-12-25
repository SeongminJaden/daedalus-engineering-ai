"""Correct a synthetic camera-baseline scale error using independent anchors."""
import json

import numpy as np

from scripts.audit_app_camera_calibration import camera, digest, project, triangulate


def scale_fit(reconstructed, reference):
    a, b = np.asarray(reconstructed, float), np.asarray(reference, float)
    if (a.ndim != 2 or a.shape != b.shape or a.shape[1] != 3 or not len(a)
            or not np.isfinite(a).all() or not np.isfinite(b).all()):
        raise ValueError("Expected finite matched 3D points")
    denom = float(np.sum(a*a))
    if denom <= 1e-15:
        raise ValueError("Scale is unobservable at the origin")
    scale = float(np.sum(a*b)/denom)
    if scale <= 0:
        raise ValueError("Expected positive scale")
    return scale


def audit():
    anchors = np.array([[x, y, 0.] for x in (-.05, .05) for y in (-.03, .03)])
    test = np.array([[x, y, z] for x in (-.03, .03) for y in (-.02, .02) for z in (.01, .025)])
    cams = [camera(c, [0., 0., .01]) for c in ((-.25, -.6, .5), (.25, -.6, .5))]
    scaled = [dict(c, t=(np.asarray(c["t"])*1.1).tolist()) for c in cams]
    def rebuild(points):
        return np.array([triangulate(scaled, [project(c, p) for c in cams]) for p in points])
    a, b = rebuild(anchors), rebuild(test)
    correction = scale_fit(a, anchors)
    return dict(schema="daedalus.app_metric_scale.v1",
                source_sha256=digest(dict(anchors=anchors.tolist(), heldout=test.tolist(), cameras=cams)),
                calibration_sha256=digest(scaled), imposed_scale=1.1, fitted_scale=correction,
                anchor_count=len(a), heldout_count=len(b),
                uncorrected_max_mm=float(np.linalg.norm(b-test, axis=1).max()*1000),
                corrected_max_mm=float(np.linalg.norm(b*correction-test, axis=1).max()*1000),
                scope="Scale about the known world origin only. Translation, rotation, noise and "
                      "APP execution are unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
