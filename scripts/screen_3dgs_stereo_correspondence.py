"""Check synthetic stereo matches before attributing errors to camera calibration."""
import hashlib
import json

import numpy as np

from scripts import audit_3dgs_editor_return as ply
from scripts import prepare_web_3dgs_fixture as fixture
from scripts import screen_3dgs_camera_calibration as camera
from scripts import screen_3dgs_stereo_registration as stereo


def fundamental(first, second, rig):
    eye1, _ = camera.basis(first)
    eye2, _ = camera.basis(second)
    if np.linalg.norm(eye2-eye1) < 1e-9:
        raise ValueError("Stereo cameras require a nonzero baseline")
    p1, p2 = (stereo.matrix(view, rig) for view in (first, second))
    x, y, z = p2 @ np.r_[eye1, 1.]
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    f = cross @ p2 @ np.linalg.pinv(p1)
    norm = np.linalg.norm(f)
    if norm < 1e-12 or not np.isfinite(f).all():
        raise ValueError("Degenerate epipolar geometry")
    return f/norm


def sampson_pixels(first, second, f):
    a, b = np.asarray(first, float), np.asarray(second, float)
    f = np.asarray(f, float)
    if (a.ndim != 2 or a.shape[1] != 2 or a.shape != b.shape or not len(a)
            or f.shape != (3, 3) or not all(np.isfinite(v).all() for v in (a, b, f))):
        raise ValueError("Expected matched finite pixel pairs and a fundamental matrix")
    a = np.column_stack((a, np.ones(len(a))))
    b = np.column_stack((b, np.ones(len(b))))
    fa, ftb = a @ f.T, b @ f
    denominator = np.sum(fa[:, :2]**2 + ftb[:, :2]**2, axis=1)
    if np.any(denominator < 1e-20):
        raise ValueError("Undefined epipolar distance")
    return np.abs(np.sum(b*fa, axis=1))/np.sqrt(denominator)


def audit():
    source = fixture.encode()
    if hashlib.sha256(source).hexdigest() != ply.SOURCE_SHA:
        raise ValueError("Changed synthetic source")
    fields = ply.parse_ply(source)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
    groups = np.array([label for label, _, _ in fixture.points()])
    rig = camera.RIG
    first, second = rig["cameras"]
    pixels = np.stack([camera.project_points(xyz, view, rig)[1] for view in (first, second)])
    f = fundamental(first, second, rig)
    # Swap one plate and one guard correspondence in the second image only.
    i, j = int(np.flatnonzero(groups == "plate")[0]), int(np.flatnonzero(groups == "guard")[0])
    swapped = pixels.copy()
    swapped[1, [i, j]] = swapped[1, [j, i]]
    rows = {}
    for name, pair in (("identity", pixels), ("swapped", swapped)):
        errors = sampson_pixels(pair[0], pair[1], f)
        rows[name] = dict(matches=len(errors), max_sampson_px=float(errors.max()),
                          rms_sampson_px=float(np.sqrt(np.mean(errors**2))),
                          over_1px=int((errors > 1).sum()),
                          witness_indices=np.flatnonzero(errors > 1).tolist())
    reconstructed = stereo.triangulate(pixels, (first, second), rig)
    # A wrong match displaced along its epipolar line passes this check.
    index = j
    line = f @ np.r_[pixels[0, index], 1.]
    direction = np.array([-line[1], line[0]])
    direction /= np.linalg.norm(direction)
    changed = pixels[:, index:index+1].copy()
    changed[1, 0] += 2.*direction
    blind_residual = sampson_pixels(changed[0], changed[1], f)[0]
    blind_point = stereo.triangulate(changed, (first, second), rig)[0]
    blind = dict(index=index, second_image_shift_px=2.,
                 sampson_px=float(blind_residual),
                 reconstruction_error_mm=float(np.linalg.norm(blind_point-xyz[index])*1000))
    return dict(schema="daedalus.synthetic_stereo_correspondence.v1", source_sha256=ply.SOURCE_SHA,
                rig_sha256=hashlib.sha256(json.dumps(rig, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                swapped_indices=[i, j], rows=rows, along_line_control=blind,
                identity_max_reconstruction_error_mm=float(np.linalg.norm(reconstructed-xyz, axis=1).max()*1000),
                service_result_verified=False, spending_authorized=False,
                scope="Exact synthetic center correspondences and fixed pinhole cameras. "
                      "Sampson distance is a first-order epipolar residual. An epipolar-consistent "
                      "match can still be wrong; this does not measure capture or service output.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
