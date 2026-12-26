"""Sample finite pin silhouettes against opaque workcell triangles."""
import hashlib
import json

import numpy as np
import trimesh

from scripts.check_complex_workcell_motion_visibility import CAMERA
from scripts.prepare_complex_workcell_motion import SOURCE, TRACKS, build, sample

VIEWS = {"original": CAMERA, "elevated": [.025, 1.7, .3]}
TIMES = (0, .125, .25, .5, .75, .875, 1)
GRID = 7


def hits(triangles, origin, directions):
    """Nearest positive double-sided hit for each unit ray, or infinity."""
    tri = np.asarray(triangles, dtype=float)
    origin, d = np.asarray(origin, dtype=float), np.asarray(directions, dtype=float)
    if (tri.ndim != 3 or tri.shape[1:] != (3, 3) or origin.shape != (3,)
            or d.ndim != 2 or d.shape[1] != 3 or not np.isfinite(tri).all()
            or not np.isfinite(origin).all() or not np.isfinite(d).all()
            or not np.allclose(np.linalg.norm(d, axis=1), 1)):
        raise ValueError("Invalid triangles or rays")
    result = np.full(len(d), np.inf)
    for start in range(0, len(tri), 2048):
        a, b, c = np.moveaxis(tri[start:start+2048], 1, 0)
        e1, e2 = b-a, c-a
        p = np.cross(d[:, None, :], e2[None, :, :])
        det = np.einsum("tj,rtj->rt", e1, p)
        inv = np.zeros_like(det)
        valid = np.abs(det) > 1e-12
        inv[valid] = 1/det[valid]
        delta = origin-a
        u = np.einsum("tj,rtj->rt", delta, p)*inv
        q = np.cross(delta, e1)
        v = np.einsum("rj,tj->rt", d, q)*inv
        t = np.einsum("tj,tj->t", e2, q)[None, :]*inv
        valid &= (u >= -1e-10) & (v >= -1e-10) & (u+v <= 1+1e-10) & (t > 1e-8)
        result = np.minimum(result, np.min(np.where(valid, t, np.inf), axis=1))
    return result


def silhouette_rays(tri, eye, grid=GRID):
    """Sample cell centers in the target's perspective bounding rectangle."""
    tri, eye = np.asarray(tri), np.asarray(eye)
    forward = tri.reshape(-1, 3).mean(axis=0)-eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 1., 0.])
    if np.linalg.norm(right) < 1e-8:
        raise ValueError("Camera direction parallel to up")
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    delta = tri.reshape(-1, 3)-eye
    depth = delta @ forward
    if grid < 1 or np.any(depth <= 0):
        raise ValueError("Invalid grid or target behind camera")
    x, y = (delta @ right)/depth, (delta @ up)/depth
    xs = x.min()+(np.arange(grid)+.5)*(x.max()-x.min())/grid
    ys = y.min()+(np.arange(grid)+.5)*(y.max()-y.min())/grid
    xx, yy = np.meshgrid(xs, ys)
    d = forward+xx.ravel()[:, None]*right+yy.ravel()[:, None]*up
    return d/np.linalg.norm(d, axis=1)[:, None]


def audit():
    animated, _ = build()
    scene = trimesh.load_scene(SOURCE, process=False)
    moving, static = {}, []
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        tri = np.asarray(mesh.triangles)
        if name in TRACKS:
            moving[name] = tri
        else:
            static.append(tri)
    if set(moving) != set(TRACKS):
        raise ValueError("Missing target")
    static = np.concatenate(static)
    rows = []
    for view, eye in VIEWS.items():
        eye = np.asarray(eye)
        for time in TIMES:
            offsets = sample(animated, time)
            for name in TRACKS:
                target = moving[name]+offsets[name]
                rays = silhouette_rays(target, eye)
                target_dist = hits(target, eye, rays)
                mask = np.isfinite(target_dist)
                # Restrict static triangles to the swept box of actual target hits.
                points = np.vstack([eye, eye+rays[mask]*target_dist[mask, None]])
                lo, hi = points.min(axis=0), points.max(axis=0)
                candidate = static[(static.max(axis=1) >= lo).all(axis=1)
                                   & (static.min(axis=1) <= hi).all(axis=1)]
                blocker = hits(candidate, eye, rays)
                for other in TRACKS:
                    if other != name:
                        blocker = np.minimum(blocker, hits(moving[other]+offsets[other], eye, rays))
                occluded = mask & (blocker < target_dist-1e-7)
                rows.append(dict(view=view, time_s=time, node=name, target_samples=int(mask.sum()),
                                 occluded_samples=int(occluded.sum()), visible_samples=int((mask & ~occluded).sum())))
    return dict(schema="daedalus.workcell_motion_silhouette.v1",
                animation_sha256=hashlib.sha256(animated).hexdigest(), views=VIEWS, grid=GRID,
                rows=rows, scope="Perspective cell-center rays over each target rectangle. Opaque double-sided triangles; no rendered pixels, sensor noise, mounting or service output.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
