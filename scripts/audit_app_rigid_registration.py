"""Test metric rigid and similarity registration on synthetic APP landmarks."""
import json

import numpy as np

from scripts.audit_app_camera_calibration import digest


def fit(source, reference, allow_scale=False):
    """Fit row-vector source @ rotation * scale + translation to reference."""
    a, b = np.asarray(source, float), np.asarray(reference, float)
    if (a.ndim != 2 or a.shape != b.shape or a.shape[1] != 3 or len(a) < 3
            or not np.isfinite(a).all() or not np.isfinite(b).all()):
        raise ValueError("Expected at least three finite matched 3D anchors")
    ac, bc = a.mean(axis=0), b.mean(axis=0)
    x, y = a-ac, b-bc
    if np.linalg.matrix_rank(x) < 2 or np.linalg.matrix_rank(y) < 2:
        raise ValueError("Collinear anchors cannot determine a 3D rotation")
    u, singular, vt = np.linalg.svd(x.T @ y)
    sign = np.ones(3)
    sign[-1] = 1 if np.linalg.det(u @ vt) >= 0 else -1
    rotation = (u * sign) @ vt
    scale = float(np.dot(singular, sign) / np.sum(x*x)) if allow_scale else 1.
    if scale <= 0:
        raise ValueError("Nonpositive fitted scale")
    return rotation, scale, bc - scale * ac @ rotation


def transform(points, model):
    rotation, scale, translation = model
    return np.asarray(points) @ rotation * scale + translation


def audit():
    anchors = np.array([[x, y, z] for x in (-.05, .05)
                        for y in (-.03, .03) for z in (0., .02)])
    heldout = np.array([[x, y, z] for x in (-.03, .03)
                        for y in (-.02, .02) for z in (.01, .025)])
    angle = np.deg2rad(4)
    rotation = np.array([[np.cos(angle), -np.sin(angle), 0],
                         [np.sin(angle), np.cos(angle), 0], [0, 0, 1]])
    translation = np.array([.01, -.004, .003])
    def observe(points):
        return points @ rotation * 1.1 + translation
    observed_anchors, observed_test = observe(anchors), observe(heldout)
    def error(points):
        return float(np.linalg.norm(points-heldout, axis=1).max()*1000)
    def evaluate(allow_scale):
        model = fit(observed_anchors, anchors, allow_scale)
        return dict(scale=model[1], rotation=model[0].tolist(),
                    translation_m=model[2].tolist(),
                    heldout_max_mm=error(transform(observed_test, model)))
    return dict(schema="daedalus.app_rigid_registration.v1",
                source_sha256=digest(dict(anchors=anchors.tolist(), heldout=heldout.tolist(),
                                         rotation=rotation.tolist(), translation=translation.tolist(),
                                         scale=1.1)),
                anchor_count=len(anchors), heldout_count=len(heldout),
                unregistered_max_mm=error(observed_test), rigid=evaluate(False),
                similarity=evaluate(True),
                scope="Synthetic matched metric landmarks. Similarity can hide scale error; "
                      "report its fitted scale separately. No APP or camera reconstruction measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
