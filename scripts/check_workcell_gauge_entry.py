"""Find first swept-cylinder surface intrusion on a registered workcell bushing."""
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.check_workcell_full_depth_gauge import RADIUS_M, SOURCE
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.compare_complex_camera_pair import source_bytes
from scripts.screen_complex_bushing_quantization import quantize

REFERENCE = ("complex-workcell-tilted-gauge-v1.json",
             "b6b320e9875809cf8fc0dbaad762cc461fe56525fe9c7cd5b63fbe6a3e85e3c1")
ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def first_intrusion(triangles, origin, axis, radius, start):
    """Minimize insertion coordinate over triangle points inside a solid cylinder."""
    tri, origin, axis = np.asarray(triangles, float), np.asarray(origin, float), np.asarray(axis, float)
    if (tri.ndim != 3 or tri.shape[1:] != (3, 3) or not len(tri) or origin.shape != (3,)
            or axis.shape != (3,) or not np.isfinite(tri).all() or not np.isfinite(origin).all()
            or not np.isfinite(axis).all() or not np.isclose(np.linalg.norm(axis), 1)
            or not np.isfinite([radius, start]).all() or radius <= 0):
        raise ValueError("Invalid swept gauge")
    u = np.array([1., 0., 0.])
    if abs(u @ axis) > .9:
        u = np.array([0., 0., 1.])
    u -= (u @ axis)*axis
    u /= np.linalg.norm(u)
    v = np.cross(u, axis)
    delta = tri-origin
    p = np.stack([delta @ u, delta @ v], axis=2)
    s = -(delta @ axis)
    if start > s.min():
        raise ValueError("Start must precede the mesh")
    best, face, weights = np.inf, None, None

    def consider(w, valid):
        nonlocal best, face, weights
        t = (w*s).sum(axis=1)
        t = np.where(valid, t, np.inf)
        i = int(np.argmin(t))
        if t[i] < best:
            best, face, weights = float(t[i]), i, w[i].copy()

    n = len(tri)
    eye = np.eye(3)
    for j in range(3):
        w = np.broadcast_to(eye[j], (n, 3))
        consider(w, (p[:, j]**2).sum(axis=1) <= radius**2)
        k = (j+1)%3
        a, d = p[:, j], p[:, k]-p[:, j]
        aa = (d*d).sum(axis=1)
        bb = 2*(a*d).sum(axis=1)
        cc = (a*a).sum(axis=1)-radius**2
        disc = bb*bb-4*aa*cc
        root = np.sqrt(np.maximum(disc, 0))
        for sign in (-1, 1):
            t = np.divide(-bb+sign*root, 2*aa, out=np.zeros(n), where=aa > 0)
            w = (1-t[:, None])*eye[j]+t[:, None]*eye[k]
            consider(w, (aa > 0)&(disc >= 0)&(t >= 0)&(t <= 1))
    # The remaining extremum lies on the disk boundary inside the projected face.
    e, f = p[:, 1]-p[:, 0], p[:, 2]-p[:, 0]
    det = e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]
    valid = np.abs(det) > 1e-24
    ds, dt = s[:, 1]-s[:, 0], s[:, 2]-s[:, 0]
    gu = np.divide(ds*f[:, 1]-dt*e[:, 1], det, out=np.zeros(n), where=valid)
    gv = np.divide(e[:, 0]*dt-f[:, 0]*ds, det, out=np.zeros(n), where=valid)
    norm = np.hypot(gu, gv)
    q = np.column_stack([np.divide(-radius*gu, norm, out=np.zeros(n), where=norm > 0),
                         np.divide(-radius*gv, norm, out=np.zeros(n), where=norm > 0)])
    d = q-p[:, 0]
    b = np.divide(d[:, 0]*f[:, 1]-d[:, 1]*f[:, 0], det, out=np.zeros(n), where=valid)
    c = np.divide(e[:, 0]*d[:, 1]-e[:, 1]*d[:, 0], det, out=np.zeros(n), where=valid)
    consider(np.column_stack([1-b-c, b, c]), valid&(b >= 0)&(c >= 0)&(b+c <= 1))
    if face is None:
        return dict(status="no_surface_intrusion", depth_m=None, witness_m=None, face_index=None)
    point = weights @ tri[face]
    return dict(status="surface_intrusion", depth_m=best-start, witness_m=point.tolist(), face_index=face)


def audit():
    ref_bytes = (ROOT/REFERENCE[0]).read_bytes()
    if hashlib.sha256(ref_bytes).hexdigest() != REFERENCE[1]:
        raise ValueError("Changed tilted-gauge reference")
    reference = json.loads(ref_bytes)
    summary = next(s for s in reference["summaries"] if s["tilt_deg"]==.05 and s["azimuth_deg"]==0)
    node = summary["witnesses"]["12"]["node"]
    raw = source_bytes(SOURCE)
    blobs = {"source": raw, **{str(b): quantize(raw, b)[0] for b in (12, 14)}}
    meshes = {k: mesh_at(load(blob), node) for k, blob in blobs.items()}
    if any(m is None for m in meshes.values()):
        raise ValueError("Missing selected bushing")
    origin = meshes["source"].bounds.mean(axis=0)
    theta = np.deg2rad(.05)
    axis = np.array([np.sin(theta), np.cos(theta), 0.])
    start = min(float((-(m.vertices-origin) @ axis).min()) for m in meshes.values())-.001
    results = {k: first_intrusion(m.triangles, origin, axis, RADIUS_M, start) for k, m in meshes.items()}
    return dict(schema="daedalus.workcell_gauge_entry.v1", reference_sha256=REFERENCE[1], node=node,
                tilt_deg=.05, azimuth_deg=0, radius_m=RADIUS_M, origin_m=origin.tolist(),
                axis=axis.tolist(), start_coordinate_m=start,
                hashes={k: hashlib.sha256(v).hexdigest() for k, v in blobs.items()}, results=results,
                scope="Swept solid cylinder from a common approach plane to first surface intrusion. "
                "One preselected bushing and orientation. No contact forces or service result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
