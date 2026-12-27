"""Measure projected target visibility with a small perspective depth buffer."""
import json

import numpy as np
import trimesh

from scripts import study_workcell_moving_shutter as shutter
from scripts.audit_web_visibility_return import geometry, at_time, nearby
from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.project_complex_workcell_motion import project

CAMERA_TARGET = (.025, .78, 0.)


def raster_depth(triangles, eye, bounds, scale):
    """Depth at pixel centers in a cropped image; triangles must be in front."""
    if type(scale) is not int or not 1 <= scale <= 4:
        raise ValueError("Expected integer supersampling in [1, 4]")
    x0, y0, x1, y1 = bounds
    if not (0 <= x0 < x1 <= 1280 and 0 <= y0 < y1 <= 720):
        raise ValueError("Invalid crop")
    depth = np.full(((y1-y0)*scale, (x1-x0)*scale), np.inf)
    triangles = np.asarray(triangles, dtype=float).reshape(-1, 3, 3)
    if not len(triangles):
        return depth
    pixels, z = project(triangles.reshape(-1, 3), eye, CAMERA_TARGET, (0, 1, 0))
    pixels, z = pixels.reshape(-1, 3, 2), z.reshape(-1, 3)
    pixels = (pixels - [x0, y0]) * scale
    for xy, zz in zip(pixels, z):
        lo = np.maximum(np.floor(xy.min(axis=0)).astype(int), 0)
        hi = np.minimum(np.ceil(xy.max(axis=0)).astype(int), [depth.shape[1], depth.shape[0]])
        if np.any(lo >= hi):
            continue
        a, b, c = xy
        ab, ac = b-a, c-a
        det = ab[0]*ac[1] - ab[1]*ac[0]
        if abs(det) < 1e-12:
            continue
        yy, xx = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]]
        dx, dy = xx+.5-a[0], yy+.5-a[1]
        u = (dx*ac[1]-dy*ac[0])/det
        v = (ab[0]*dy-ab[1]*dx)/det
        inside = (u >= -1e-10) & (v >= -1e-10) & (u+v <= 1+1e-10)
        inverse = (1-u-v)/zz[0] + u/zz[1] + v/zz[2]
        patch = depth[lo[1]:hi[1], lo[0]:hi[0]]
        np.minimum(patch, np.where(inside & (inverse > 0), 1/np.maximum(inverse, 1e-30), np.inf), out=patch)
    return depth


def audit():
    source, _, omission = shutter.prepare()
    scene = geometry(omission)
    box = trimesh.creation.box(extents=shutter.screen.EXTENTS).triangles
    rows = []
    for time in (.25, .375, .5):
        static, pins = at_time(scene, time)
        vertices, target = pins[shutter.screen.TARGET]
        others = [tri for name, (_, tri) in pins.items() if name != shutter.screen.TARGET]
        center = np.asarray(shutter.screen.CENTER) + [
            np.interp(time, shutter.TIMES, shutter.OFFSETS), 0., 0.]
        for view in ("original", "elevated"):
            eye = np.asarray(VIEWS[view])
            pixels, _ = project(vertices, eye, CAMERA_TARGET, (0, 1, 0))
            lo = np.maximum(np.floor(pixels.min(axis=0)).astype(int)-1, [0, 0])
            hi = np.minimum(np.ceil(pixels.max(axis=0)).astype(int)+1, [1280, 720])
            bounds = (*lo, *hi)
            blockers = nearby(np.concatenate([static, *others]), eye, vertices)
            # A scene triangle crossing the camera plane requires clipping.
            # Reject it instead of silently dropping it.
            for scale in (1, 2, 4):
                td = raster_depth(target, eye, bounds, scale)
                sd = raster_depth(blockers, eye, bounds, scale)
                hd = raster_depth(box+center, eye, bounds, scale)
                mask = np.isfinite(td)
                scene_blocked = mask & (sd < td-1e-7)
                shutter_blocked = mask & ~scene_blocked & (hd < td-1e-7)
                rows.append(dict(time_s=time, view=view, scale=scale,
                                 target_samples=int(mask.sum()), scene_blocked=int(scene_blocked.sum()),
                                 shutter_blocked=int(shutter_blocked.sum()),
                                 visible=int((mask & ~scene_blocked & ~shutter_blocked).sum())))
    return dict(schema="daedalus.shutter_raster_visibility.v1", source_sha256=shutter.screen.digest(source),
                omission_sha256=shutter.screen.digest(omission), rows=rows,
                scope="Opaque pinhole depth raster at pixel centers in a cropped target ROI. "
                      "Supersampling approximates projected area. No lighting, exposure or detector model.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
