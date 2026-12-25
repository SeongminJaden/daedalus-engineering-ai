"""Project the two synthetic workcell pin tracks into a fixed pinhole camera."""
import hashlib
import json

import numpy as np
import trimesh

from scripts.prepare_complex_workcell_motion import SOURCE, TRACKS, build, sample


def project(points, eye, target, up, width=1280, height=720, vfov_deg=50):
    points, eye, target, up = map(lambda v: np.asarray(v, dtype=float), (points, eye, target, up))
    if (points.ndim != 2 or points.shape[1] != 3 or not all(np.isfinite(v).all() for v in (points,eye,target,up))
            or width <= 0 or height <= 0 or not 0 < vfov_deg < 180):
        raise ValueError("Invalid camera or points")
    forward = target - eye
    if np.linalg.norm(forward) < 1e-12:
        raise ValueError("Degenerate camera direction")
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, up)
    if np.linalg.norm(right) < 1e-12:
        raise ValueError("Degenerate camera up")
    right /= np.linalg.norm(right)
    vertical = np.cross(right, forward)
    relative = points - eye
    depth = relative @ forward
    if np.any(depth <= 0):
        raise ValueError("Point behind camera")
    focal = height / (2*np.tan(np.deg2rad(vfov_deg)/2))
    return np.column_stack((width/2 + focal*(relative @ right)/depth,
                            height/2 - focal*(relative @ vertical)/depth)), depth


def audit():
    animated, _ = build()  # verifies the source digest
    scene = trimesh.load_scene(SOURCE, process=False)
    centers = {}
    for name in TRACKS:
        transform, geom = scene.graph[name]
        if not np.allclose(transform, np.eye(4), rtol=0, atol=1e-12):
            raise ValueError("Expected identity root")
        centers[name] = scene.geometry[geom].bounds.mean(axis=0)
    camera = dict(eye=[.025,1.3,1.0], target=[.025,.78,0], up=[0,1,0],
                  width=1280, height=720, vfov_deg=50)
    names = list(TRACKS)
    baseline, _ = project([centers[n] for n in names], **camera)
    rows = []
    for t in (0, .125, .25, .5, .75, .875, 1):
        offsets = sample(animated, t)
        pixels, depth = project([centers[n]+offsets[n] for n in names], **camera)
        for i,n in enumerate(names):
            rows.append(dict(time_s=t, node=n, pixel_xy=pixels[i].tolist(), depth_m=float(depth[i]),
                             frozen_pixel_xy=baseline[i].tolist(),
                             frozen_displacement_px=float(np.linalg.norm(pixels[i]-baseline[i]))))
    return dict(schema="daedalus.workcell_motion_projection.v1",
                animated_sha256=hashlib.sha256(animated).hexdigest(), camera=camera, rows=rows,
                scope="Projected bounding-box centers at sampled times. Visibility and occlusion are unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
