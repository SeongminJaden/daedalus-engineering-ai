"""Measure local pinhole calibration observability for the synthetic 3DGS fixture."""
import json

import numpy as np

from scripts import audit_3dgs_editor_return as ply
from scripts import prepare_web_3dgs_fixture as fixture
from scripts import screen_3dgs_camera_calibration as camera

PARAMETERS = ("tx", "ty", "tz", "rx", "ry", "rz", "log_focal")
# Columns correspond to 1 mm, 1 mrad and 1% log focal perturbations.
SCALES = np.array([.001, .001, .001, .001, .001, .001, .01])


def jacobian(local, rig):
    local = np.asarray(local, dtype=float)
    if local.ndim != 2 or local.shape[1] != 3 or not len(local) or not np.isfinite(local).all():
        raise ValueError("Expected finite camera-frame points")
    rows = []
    for x, y, z in local:
        if z <= .01:
            raise ValueError("Point behind near plane")
        proj = np.array([[rig["fx"]/z, 0., -rig["fx"]*x/z**2],
                         [0., rig["fy"]/z, -rig["fy"]*y/z**2]])
        cross = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
        focal = np.array([[rig["fx"]*x/z], [rig["fy"]*y/z]])
        rows.append(np.column_stack((-proj, proj @ cross, focal)) * SCALES)
    return np.concatenate(rows, axis=0)


def spectrum(local, rig):
    j = jacobian(local, rig)
    singular = np.linalg.svd(j, compute_uv=False)
    # Normalize by sqrt(point count) so groups of different size are comparable.
    normalized = singular / np.sqrt(len(local))
    rank = int((singular > singular[0] * 1e-8).sum())
    return dict(points=len(local), rank=rank, singular_px_per_scaled_step=normalized.tolist(),
                condition=float(singular[0]/singular[-1]) if rank == len(PARAMETERS) else None)


def audit():
    blob = fixture.encode()
    import hashlib
    if hashlib.sha256(blob).hexdigest() != ply.SOURCE_SHA:
        raise ValueError("Changed source")
    fields = ply.parse_ply(blob)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
    labels = np.array([label for label, _, _ in fixture.points()])
    result = {}
    for view in camera.RIG["cameras"]:
        local, _ = camera.project_points(xyz, view, camera.RIG)
        result[view["name"]] = {name: spectrum(local[mask], camera.RIG) for name, mask in
                                (("all", np.ones(len(xyz), dtype=bool)), ("plate", labels == "plate"),
                                 ("guard", labels == "guard"))}
    return dict(schema="daedalus.synthetic_camera_observability.v1", source_sha256=ply.SOURCE_SHA,
                parameters=list(PARAMETERS), parameter_scales=SCALES.tolist(), views=result,
                scope="Local linearization of known center correspondences. Translation and rotation "
                      "are camera-frame perturbations; focal length is shared in x and y. "
                      "No detector noise, occlusion, real calibration or service result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
