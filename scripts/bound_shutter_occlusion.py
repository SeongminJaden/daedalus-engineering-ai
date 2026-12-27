"""Bound moving-shutter intersections with fixed camera rays on a pin plateau."""
import io
import json

import numpy as np
import trimesh

from scripts import study_workcell_moving_shutter as shutter
from scripts.audit_web_visibility_return import geometry, at_time, first_hit
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays
from scripts.prepare_animated_slide import parse


def clip_polygon(poly, normal, limit):
    """Clip a convex polygon in (ray fraction, time fraction) to n·p <= limit."""
    if not poly:
        return []
    result = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = float(normal @ a - limit), float(normal @ b - limit)
        if da <= 0:
            result.append(a)
        if (da <= 0) != (db <= 0):
            result.append(a + (b - a) * (da / (da - db)))
    return result


def interval(eye, end, low, high, delta):
    """Return time fractions when a ray segment intersects a translating AABB."""
    eye, end, low, high, delta = map(lambda x: np.asarray(x, dtype=float), (eye, end, low, high, delta))
    if any(x.shape != (3,) or not np.isfinite(x).all() for x in (eye, end, low, high, delta)) or np.any(low > high):
        raise ValueError("Invalid segment or box")
    ray = end - eye
    poly = [np.array(p, dtype=float) for p in ((0, 0), (1, 0), (1, 1), (0, 1))]
    for axis in range(3):
        poly = clip_polygon(poly, np.array([-ray[axis], delta[axis]]), eye[axis] - low[axis])
        poly = clip_polygon(poly, np.array([ray[axis], -delta[axis]]), high[axis] - eye[axis])
    if not poly:
        return None
    return [max(0., min(float(p[1]) for p in poly)), min(1., max(float(p[1]) for p in poly))]


def audit(view="elevated"):
    if view not in ("original", "elevated"):
        raise ValueError("Unknown registered camera view")
    moving, _, omission = shutter.prepare()
    doc, binary = parse(moving)
    node, = [n for n in doc["nodes"] if n.get("name") == shutter.screen.SCREEN]
    node_index = doc["nodes"].index(node)
    clip, = doc["animations"]
    channel, = [c for c in clip["channels"] if c["target"]["node"] == node_index]
    sampler = clip["samplers"][channel["sampler"]]

    def read(index, width):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        if a["componentType"] != 5126 or v.get("byteStride"):
            raise ValueError("Unsupported shutter track")
        return np.frombuffer(binary, dtype="<f4", count=a["count"]*width,
                             offset=v.get("byteOffset", 0)+a.get("byteOffset", 0)).reshape(-1, width)

    times, positions = read(sampler["input"], 1)[:, 0], read(sampler["output"], 3)
    if list(times) != list(shutter.TIMES) or sampler["interpolation"] != "LINEAR":
        raise ValueError("Changed shutter timing")
    t0, t1 = .25, .5
    i, j = list(times).index(t0), list(times).index(t1)
    scene = trimesh.load_scene(io.BytesIO(moving), file_type="glb", process=False)
    transform, geom = scene.graph[shutter.screen.SCREEN]
    vertices = trimesh.transform_points(scene.geometry[geom].vertices, transform)
    local = vertices - positions[0]
    low, high = local.min(axis=0) + positions[i], local.max(axis=0) + positions[i]
    delta = positions[j].astype(float) - positions[i]
    baseline = geometry(omission)
    _, p0 = at_time(baseline, t0)
    _, p1 = at_time(baseline, t1)
    target_vertices, triangles = p0[shutter.screen.TARGET]
    if not np.array_equal(target_vertices, p1[shutter.screen.TARGET][0]):
        raise ValueError("Target must remain stationary on this interval")
    eye = np.asarray(VIEWS[view])
    rows = []
    for pixel, ray, in_frame in camera_rays(target_vertices, eye):
        hit = first_hit(triangles, eye, ray) if in_frame else np.inf
        span = interval(eye, eye + ray * max(0., hit-1e-7), low, high, delta) if np.isfinite(hit) else None
        seconds = [t0 + x*(t1-t0) for x in span] if span else None
        rows.append(dict(pixel_px=list(pixel), target_hit=bool(np.isfinite(hit)), blocked_s=seconds))
    spans = [r["blocked_s"] for r in rows if r["target_hit"]]
    common = ([max(s[0] for s in spans), min(s[1] for s in spans)]
              if spans and all(s is not None for s in spans) else None)
    if common and common[0] > common[1]:
        common = None
    return dict(schema="daedalus.shutter_ray_intervals.v1", source_sha256=shutter.screen.digest(moving),
                view=view, target=shutter.screen.TARGET, interval_s=[t0, t1],
                target_rays=len(spans), all_ray_blocked_interval_s=common,
                common_duration_s=common[1]-common[0] if common else 0., rays=rows,
                scope="Continuous shutter-only intersection of fixed rays during a stationary target plateau. "
                      "Other occluders, image coverage, exposure and detection are excluded.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
