"""Sample target-image rays against the pinned animated workcell source."""
import hashlib
import json

import numpy as np
import trimesh

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_complex_workcell_motion import SOURCE, TRACKS, build, sample
from scripts.project_complex_workcell_motion import project

VIEWS = {"original": [.025, 1.3, 1.], "elevated": [.025, 1.7, .3],
         "reverse": [.025, 1.3, -1.]}


def camera_rays(vertices, eye, target=(.025, .78, 0), size=5):
    """Return rays on a regular projected bounding-box grid, including misses."""
    if type(size) is not int or size < 2:
        raise ValueError("Grid size must be at least two")
    eye = np.asarray(eye, dtype=float)
    pixels, _ = project(vertices, eye, target, [0, 1, 0])
    lo, hi = pixels.min(axis=0), pixels.max(axis=0)
    forward = np.asarray(target) - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0, 1, 0])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    focal = 720 / (2 * np.tan(np.deg2rad(50) / 2))
    for y in lo[1] + (np.arange(size) + .5) * (hi[1] - lo[1]) / size:
        for x in lo[0] + (np.arange(size) + .5) * (hi[0] - lo[0]) / size:
            ray = forward + (x - 640) / focal * right - (y - 360) / focal * up
            yield (float(x), float(y)), ray / np.linalg.norm(ray), 0 <= x < 1280 and 0 <= y < 720


def nearby(triangles, eye, vertices):
    """Conservatively retain triangles intersecting the camera-to-target AABB."""
    lo = np.minimum(eye, vertices.min(axis=0))
    hi = np.maximum(eye, vertices.max(axis=0))
    mask = (triangles.max(axis=1) >= lo).all(axis=1) & (triangles.min(axis=1) <= hi).all(axis=1)
    return triangles[mask]


def audit(times=(.25, .5)):
    times = tuple(times)
    if not times or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times):
        raise ValueError("Expected finite clip times in [0, 1]")
    animated, _ = build()
    scene = trimesh.load_scene(SOURCE, process=False)
    moving, fixed = {}, []
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        if name in TRACKS:
            moving[name] = mesh
        else:
            fixed.append(mesh.triangles)
    if set(moving) != set(TRACKS):
        raise ValueError("Missing target")
    static = np.concatenate(fixed)
    rows = []
    for view, eye in VIEWS.items():
        eye = np.asarray(eye)
        for time in times:
            offsets = sample(animated, time)
            for name in TRACKS:
                vertices = moving[name].vertices + offsets[name]
                target = moving[name].triangles + offsets[name]
                others = [moving[n].triangles + offsets[n] for n in TRACKS if n != name]
                blockers = nearby(np.concatenate([static, *others]), eye, vertices)
                counts = dict(outside_frame=0, target_miss=0, occluded=0, visible=0)
                for _, ray, in_frame in camera_rays(vertices, eye):
                    if not in_frame:
                        counts["outside_frame"] += 1
                        continue
                    hit = first_hit(target, eye, ray)
                    if not np.isfinite(hit):
                        counts["target_miss"] += 1
                        continue
                    other = first_hit(blockers, eye, ray)
                    counts["occluded" if other < hit - 1e-7 else "visible"] += 1
                rows.append(dict(view=view, time_s=time, node=name, **counts))
    return dict(schema="daedalus.workcell_image_samples.v1",
                animated_sha256=hashlib.sha256(animated).hexdigest(), views=VIEWS, grid=5, rows=rows,
                scope="Sparse projected bounding-box rays, opaque triangles, fixed pinhole camera. "
                      "Counts are not rendered pixel coverage or a service result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
