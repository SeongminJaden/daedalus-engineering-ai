"""Screen projected pin motion over bounded synthetic camera exposures."""
import hashlib
import json

import numpy as np
import trimesh

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_complex_workcell_motion import SOURCE, SHA, TRACKS, build
from scripts.project_complex_workcell_motion import project

CAMERA = dict(eye=[.025,1.3,1.], target=[.025,.78,0], up=[0,1,0],
              width=1280, height=720, vfov_deg=50)
CENTERS_S = (.125, .25, .375, .5, .625, .875)
FPS = (30, 60)
NODES, WEIGHTS = np.polynomial.legendre.leggauss(8)


def moments(track, center, midpoint, duration, camera):
    mode, times, xyz = track
    times, xyz = np.asarray(times, dtype=float), np.asarray(xyz, dtype=float)
    start, end = midpoint-duration/2, midpoint+duration/2
    if (mode not in ("linear", "static") or times.ndim != 1 or not len(times)
            or xyz.shape != (len(times), 3) or not np.isfinite(times).all()
            or not np.isfinite(xyz).all() or np.any(np.diff(times) <= 0)
            or not np.isfinite([start,end]).all()
            or duration <= 0 or start < 0 or end > 1):
        raise ValueError("Invalid track or exposure outside source clip")
    edges = sorted({start, end, *(float(t) for t in times if start < t < end)})

    def pixels(ts):
        offsets = np.column_stack([np.interp(ts, times, xyz[:,i]) for i in range(3)])
        return project(np.asarray(center)+offsets, **camera)[0]

    samples, weights = [], []
    for a,b in zip(edges, edges[1:]):
        samples.extend((a+b)/2 + (b-a)/2*NODES)
        weights.extend(WEIGHTS*(b-a)/(2*duration))
    uv = pixels(samples)
    weights = np.asarray(weights)
    mean = weights @ uv
    centered = uv-mean
    covariance = (centered*weights[:,None]).T @ centered
    instant = pixels([midpoint])[0]
    return dict(centroid_px=mean.tolist(), covariance_px2=covariance.tolist(),
                rms_spread_px=float(np.sqrt(max(0., np.trace(covariance)))),
                centroid_shift_px=float(np.linalg.norm(mean-instant)))


def audit():
    animated, frozen = build()
    motion, control = tracks(animated), tracks(frozen)
    scene = trimesh.load_scene(SOURCE, process=False)
    centers = {}
    for name in TRACKS:
        transform, geom = scene.graph[name]
        if not np.allclose(transform, np.eye(4), rtol=0, atol=1e-12):
            raise ValueError("Expected identity root")
        centers[name] = scene.geometry[geom].bounds.mean(axis=0)
        if motion[name] is None or control[name] is None:
            raise ValueError("Missing registered track")
    rows = []
    for fps in FPS:
        for time in CENTERS_S:
            for name in TRACKS:
                # A 180 degree shutter is open for half the frame period.
                duration = .5/fps
                active = moments(motion[name], centers[name], time, duration, CAMERA)
                static = moments(control[name], centers[name], time, duration, CAMERA)
                rows.append(dict(fps=fps, midpoint_s=time, node=name, exposure_s=duration,
                                 motion=active, frozen=static))
    return dict(schema="daedalus.workcell_camera_exposure.v1", source_sha256=SHA,
                animated_sha256=hashlib.sha256(animated).hexdigest(), camera=CAMERA,
                rows=rows, scope="Uniform exposure of projected bounding-box centers, integrated "
                "with eight-point quadrature per linear segment. No occlusion, rasterization, "
                "sensor response, service result or physical camera is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
