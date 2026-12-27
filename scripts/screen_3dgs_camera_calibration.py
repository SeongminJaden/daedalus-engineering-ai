"""Screen synthetic 3DGS projections under calibrated pinhole camera controls."""
import hashlib
import json

import numpy as np

from scripts import audit_3dgs_editor_return as ply
from scripts import prepare_web_3dgs_fixture as fixture

SIZE = 96
FOCAL = 110.
RIG = dict(schema="daedalus.synthetic_pinhole_rig.v1", frame="fixture_world_m",
           width=SIZE, height=SIZE, fx=FOCAL, fy=FOCAL, cx=SIZE/2, cy=SIZE/2,
           cameras=[dict(name="front", eye=[.38, -.55, .31], target=[0., 0., .055], up=[0., 0., 1.]),
                    dict(name="oblique", eye=[-.48, -.36, .38], target=[0., 0., .055], up=[0., 0., 1.])])


def basis(camera):
    eye, target, up = (np.asarray(camera[k], float) for k in ("eye", "target", "up"))
    if any(v.shape != (3,) or not np.isfinite(v).all() for v in (eye, target, up)):
        raise ValueError("Invalid camera vectors")
    forward = target - eye
    length = np.linalg.norm(forward)
    if length < 1e-9:
        raise ValueError("Coincident eye and target")
    forward /= length
    right = np.cross(forward, up)
    length = np.linalg.norm(right)
    if length < 1e-9:
        raise ValueError("Camera up is parallel to view")
    right /= length
    return eye, np.stack((right, -np.cross(right, forward), forward))


def project_points(xyz, camera, rig):
    eye, rotation = basis(camera)
    xyz = np.asarray(xyz, float)
    if xyz.ndim != 2 or xyz.shape[1] != 3 or not np.isfinite(xyz).all():
        raise ValueError("Expected finite world points")
    if any(not np.isfinite(rig[k]) or rig[k] <= 0 for k in ("fx", "fy")):
        raise ValueError("Invalid focal length")
    if any(not np.isfinite(rig[k]) for k in ("cx", "cy")):
        raise ValueError("Invalid principal point")
    local = (xyz - eye) @ rotation.T
    if np.any(local[:, 2] <= .01):
        raise ValueError("Points behind the near plane")
    x, y, z = local.T
    pixels = np.column_stack((rig["fx"]*x/z + rig["cx"], rig["fy"]*y/z + rig["cy"]))
    return local, pixels


def render(blob, camera, rig):
    fields = ply.parse_ply(blob)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
    if not 0 < len(xyz) <= 2000:
        raise ValueError("Synthetic projection is limited to 2000 splats")
    scales = np.exp(np.column_stack([fields[f"scale_{i}"] for i in range(3)]))
    if not np.isfinite(scales).all() or np.any(scales <= 0) or not np.allclose(scales, scales[:, :1], rtol=1e-6, atol=0):
        raise ValueError("Only isotropic Gaussian controls are supported")
    if any(np.any(fields[f"f_rest_{i}"] != 0) for i in range(45)):
        raise ValueError("Only constant spherical harmonic color is supported")
    local, pixels = project_points(xyz, camera, rig)
    color = np.clip(.5 + .28209479177387814*np.column_stack([fields[f"f_dc_{i}"] for i in range(3)]), 0, 1)
    opacity = 1/(1+np.exp(-np.clip(fields["opacity"], -80, 80)))
    w, h = rig["width"], rig["height"]
    if type(w) is not int or type(h) is not int or not (1 <= w <= 256 and 1 <= h <= 256):
        raise ValueError("Unsupported image size")
    yy, xx = np.mgrid[:h, :w] + .5
    rgb, transmission = np.zeros((h, w, 3)), np.ones((h, w))
    for i in np.argsort(local[:, 2], kind="stable"):
        x, y, z = local[i]
        jac = np.array([[rig["fx"]/z, 0, -rig["fx"]*x/z**2],
                        [0, rig["fy"]/z, -rig["fy"]*y/z**2]])
        covariance = (jac @ jac.T) * scales[i, 0]**2 + np.eye(2)*1e-8
        inv = np.linalg.inv(covariance)
        dx, dy = xx-pixels[i, 0], yy-pixels[i, 1]
        power = inv[0, 0]*dx**2 + 2*inv[0, 1]*dx*dy + inv[1, 1]*dy**2
        alpha = opacity[i]*np.exp(-.5*power)
        rgb += (transmission*alpha)[..., None]*color[i]
        transmission *= 1-alpha
    return pixels, rgb, 1-transmission


def audit():
    source = fixture.encode()
    if ply.SOURCE_SHA != hashlib.sha256(source).hexdigest():
        raise ValueError("Changed source fixture")
    results = {}
    guard = np.array([label == "guard" for label, _, _ in fixture.points()])
    for camera in RIG["cameras"]:
        pixels, rgb, alpha = render(source, camera, RIG)
        shift = np.array([.005, 0, 0])
        wrong = dict(camera, eye=(np.asarray(camera["eye"])+shift).tolist(),
                     target=(np.asarray(camera["target"])+shift).tolist())
        bad_pixels, bad_rgb, bad_alpha = render(source, wrong, RIG)
        displacement = np.linalg.norm(bad_pixels-pixels, axis=1)
        fields = ply.parse_ply(source)
        xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
        _, repeated = project_points(xyz, camera, RIG)
        results[camera["name"]] = dict(identity_pixel_error=float(np.linalg.norm(repeated-pixels, axis=1).max()),
            guard_center_rms_px=float(np.sqrt(np.mean(displacement[guard]**2))),
            perturbed_center_rms_px=float(np.sqrt(np.mean(displacement**2))),
            perturbed_center_max_px=float(displacement.max()),
            perturbed_rgb_mae=float(np.abs(bad_rgb-rgb).mean()),
            perturbed_alpha_mae=float(np.abs(bad_alpha-alpha).mean()))
    return dict(schema="daedalus.synthetic_3dgs_camera_screen.v1", synthetic=True,
                source_sha256=ply.SOURCE_SHA, rig=RIG, perturbation_world_m=[.005, 0, 0],
                results=results, service_result_verified=False,
                scope="First-order pinhole projection of isotropic Gaussians with DC color. "
                      "The rig schema is local, not a verified AeroPyle camera-file format. "
                      "No capture, mesh conversion or service rendering is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
