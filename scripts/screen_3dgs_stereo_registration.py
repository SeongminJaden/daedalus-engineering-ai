"""Measure synthetic 3D reconstruction sensitivity to one misregistered camera."""
import hashlib
import json

import numpy as np

from scripts import audit_3dgs_editor_return as ply
from scripts import prepare_web_3dgs_fixture as fixture
from scripts import screen_3dgs_camera_calibration as camera


def matrix(view, rig):
    eye, rotation = camera.basis(view)
    intrinsics = np.array([[rig["fx"], 0, rig["cx"]], [0, rig["fy"], rig["cy"]], [0, 0, 1.]])
    return intrinsics @ np.column_stack((rotation, -rotation @ eye))


def triangulate(pixels, views, rig):
    pixels = np.asarray(pixels, float)
    if (len(views) < 2 or pixels.ndim != 3 or pixels.shape[0] != len(views)
            or pixels.shape[2] != 2 or not len(pixels[0]) or not np.isfinite(pixels).all()):
        raise ValueError("Expected matched finite pixels from at least two views")
    matrices = [matrix(v, rig) for v in views]
    points = []
    for i in range(pixels.shape[1]):
        equations = np.stack([row for p, uv in zip(matrices, pixels[:, i], strict=True)
                              for row in (uv[0]*p[2]-p[0], uv[1]*p[2]-p[1])])
        _, singular, vh = np.linalg.svd(equations)
        if singular[-2] <= singular[0]*1e-12 or abs(vh[-1, 3]) < 1e-12:
            raise ValueError("Degenerate stereo rays")
        points.append(vh[-1, :3]/vh[-1, 3])
    points = np.asarray(points)
    for view in views:
        camera.project_points(points, view, rig)  # Reject negative or near-plane depth.
    return points


def audit():
    source = fixture.encode()
    if hashlib.sha256(source).hexdigest() != ply.SOURCE_SHA:
        raise ValueError("Changed synthetic source")
    fields = ply.parse_ply(source)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
    labels = np.array([label for label, _, _ in fixture.points()])
    views, rig = camera.RIG["cameras"], camera.RIG
    pixels = np.stack([camera.project_points(xyz, v, rig)[1] for v in views])
    shift = np.array([.005, 0, 0])
    first = views[0]
    wrong = dict(first, eye=(np.asarray(first["eye"])+shift).tolist(),
                 target=(np.asarray(first["target"])+shift).tolist())
    results = {}
    for name, calibration in (("matched", views), ("first_view_shifted", [wrong, *views[1:]])):
        reconstructed = triangulate(pixels, calibration, rig)
        error = np.linalg.norm(reconstructed-xyz, axis=1)*1000
        reprojection = np.stack([camera.project_points(reconstructed, v, rig)[1] for v in calibration])
        residual = np.linalg.norm(reprojection-pixels, axis=2)
        results[name] = {group: dict(points=int(mask.sum()), rms_position_mm=float(np.sqrt(np.mean(error[mask]**2))),
                                    max_position_mm=float(error[mask].max()),
                                    rms_reprojection_px=float(np.sqrt(np.mean(residual[:, mask]**2))))
                         for group, mask in (("all", np.ones(len(xyz), bool)), ("plate", labels == "plate"),
                                             ("guard", labels == "guard"))}
    return dict(schema="daedalus.synthetic_stereo_registration.v1", source_sha256=ply.SOURCE_SHA,
                perturbation_world_m=shift.tolist(), results=results, service_result_verified=False,
                scope="Exact synthetic center correspondences and pinhole DLT. One assumed camera pose "
                      "is translated. No detection, occlusion, capture or service conversion is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
