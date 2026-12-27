"""Measure normal-transform errors on authorized synthetic robot meshes."""
import hashlib
import json

import numpy as np

from scripts import audit_web_scene_raster as scene
from scripts import audit_app_grating_tube as tube
from scripts import prepare_web_bushing_seat_case as seating
from scripts import screen_web_transform_hierarchy as hierarchy

LIGHTS = np.array([[1., 0., 0.], [0., 1., 0.], [0., 0., 1.], [1., 2., 3.]])
LIGHTS /= np.linalg.norm(LIGHTS, axis=1)[:, None]


def measure(vertices, faces, linear):
    v, f, a = np.asarray(vertices, float), np.asarray(faces), np.asarray(linear, float)
    if (v.ndim != 2 or v.shape[1] != 3 or f.ndim != 2 or f.shape[1] != 3
            or not np.issubdtype(f.dtype, np.integer) or not len(f) or f.min() < 0 or f.max() >= len(v)
            or a.shape != (3, 3) or not np.isfinite(v).all() or not np.isfinite(a).all()
            or np.linalg.det(a) <= 1e-12):
        raise ValueError("Expected finite triangles and a nonsingular orientation-preserving transform")
    tri = v[f]
    n = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0])
    valid = np.linalg.norm(n, axis=1) > 1e-12
    if not valid.any():
        raise ValueError("No valid triangles")
    tri, n = tri[valid], n[valid]
    world = tri @ a.T
    cross = np.cross(world[:, 1]-world[:, 0], world[:, 2]-world[:, 0])
    area = np.linalg.norm(cross, axis=1)
    reference = cross/area[:, None]
    correct, naive = n @ np.linalg.inv(a), n @ a.T
    correct /= np.linalg.norm(correct, axis=1)[:, None]
    naive /= np.linalg.norm(naive, axis=1)[:, None]
    angle = np.degrees(np.arctan2(np.linalg.norm(np.cross(reference, naive), axis=1),
                                  np.sum(reference*naive, axis=1)))
    lights = []
    for light in LIGHTS:
        expected = np.maximum(reference @ light, 0)
        wrong = np.maximum(naive @ light, 0)
        lights.append(dict(direction=light.tolist(),
            changed_lit_faces=int(((expected > 1e-10) != (wrong > 1e-10)).sum()),
            area_weighted_lambert_mae=float(np.average(np.abs(expected-wrong), weights=area))))
    return dict(valid_faces=len(n), degenerate_faces=int((~valid).sum()),
                max_inverse_transpose_vector_error=float(np.linalg.norm(reference-correct, axis=1).max()),
                max_direct_transform_angle_deg=float(angle.max()),
                area_weighted_angle_deg=float(np.average(angle, weights=area)), lights=lights)


def audit():
    a = hierarchy.PARENT.as_matrix() @ np.diag(hierarchy.SCALE) @ hierarchy.CHILD.as_matrix()
    web = seating.build()
    web_v, web_f = scene.scene_parts(web)[seating.BUSHING]
    app = tube.build()
    app_v, app_f = scene.scene_parts(app)["grating-forearm"]
    rows = {}
    for name, blob, v, f in (("web_seating", web, web_v, web_f), ("app_grating", app, app_v, app_f)):
        rows[name] = dict(source_sha256=hashlib.sha256(blob).hexdigest(),
                          identity=measure(v, f, np.eye(3)), affine=measure(v, f, a))
    return dict(schema="daedalus.beta_surface_normal_controls.v1", linear_transform=a.tolist(),
                rows=rows, service_result_verified=False, spending_authorized=False,
                scope="Synthetic face normals under a common positive-determinant affine transform. "
                      "Direct transformation is an intentionally incorrect control. Lambert values "
                      "omit textures, shadows and rendering. No WEB or APP output is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
