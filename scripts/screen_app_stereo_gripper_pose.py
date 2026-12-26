"""Fit a rigid workpiece pose from stereo-visible synthetic gripper landmarks."""
import json
from itertools import product

import numpy as np

from scripts import audit_app_stereo_gripper_visibility as visibility
from scripts import screen_app_stereo_baselines as stereo


def rigid_fit(source, observed):
    a, b = np.asarray(source, float), np.asarray(observed, float)
    if a.shape != b.shape or a.ndim != 2 or a.shape[1] != 3 or len(a) < 3:
        raise ValueError("At least three matched 3D points required")
    if not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Non-finite point")
    ac, bc = a.mean(axis=0), b.mean(axis=0)
    u, s, vt = np.linalg.svd((a-ac).T @ (b-bc))
    if s[1] < 1e-12:
        raise ValueError("Collinear landmarks")
    sign = np.eye(3)
    sign[2, 2] = np.linalg.det(vt.T @ u.T)
    rotation = vt.T @ sign @ u.T
    return rotation, bc-rotation @ ac


def audit():
    visible = visibility.audit()
    points = np.array([r["point"] for r in visible["rows"]
                       if r["stereo_visible"] and r["heldout_visible"]])
    cams = stereo.resized_cameras(visibility.BASELINE, visibility.RESOLUTION)
    pixels = [[stereo.camera.project(c, p) for c in cams] for p in points]
    rows = []
    for signs in product((-1., 1.), repeat=4):
        offsets = np.array(signs).reshape(2, 2)*stereo.PIXEL_ERROR
        reconstructed = np.array([stereo.camera.triangulate(cams[:2], np.array(uv[:2])+offsets)
                                  for uv in pixels])
        rotation, translation = rigid_fit(points, reconstructed)
        center = rotation @ visibility.CENTER + translation
        angle = np.degrees(np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1)))
        heldout = max(np.linalg.norm(stereo.camera.project(cams[2], rotation @ p+translation)-uv[2])
                      for p, uv in zip(points, pixels, strict=True))
        rows.append(dict(pixel_offsets=offsets.tolist(), center_error_mm=float(np.linalg.norm(center-visibility.CENTER)*1000),
                         rotation_error_deg=float(angle), max_heldout_error_px=float(heldout)))
    return dict(schema="daedalus.app_stereo_gripper_pose.v1",
                gripper_sha256=visible["gripper_sha256"], landmark_count=len(points),
                face_counts=visible["counts"], trials=rows,
                max_center_error_mm=max(r["center_error_mm"] for r in rows),
                max_rotation_error_deg=max(r["rotation_error_deg"] for r in rows),
                max_heldout_error_px=max(r["max_heldout_error_px"] for r in rows),
                scope="Synthetic rigid fit to landmarks visible in all three views. Pixel offsets "
                      "are shared within each camera across landmarks. No feature detector or APP run is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
