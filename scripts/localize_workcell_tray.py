"""Recover camera XZ translation from an unlabelled overhead tray depth mask."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import label
import trimesh

from scripts.measure_roller_visibility import first_hits


def detect(parts, camera, pitch=.002, width=106, yaw_deg=0.):
    offsets = (np.arange(width) + .5 - width/2) * pitch
    u, v = np.meshgrid(offsets, offsets)
    angle = np.radians(yaw_deg)
    x = camera[0] + (np.cos(angle)*u - np.sin(angle)*v)
    z = camera[1] + (np.sin(angle)*u + np.cos(angle)*v)
    occupied = np.zeros(x.shape, dtype=bool)
    threshold = .770
    for mesh in parts:
        lo, hi = mesh.bounds
        if hi[1] < threshold:
            continue
        roi = (x >= lo[0]) & (x <= hi[0]) & (z >= lo[2]) & (z <= hi[2])
        if roi.any():
            height, _ = first_hits([("", mesh)], 1, 1, x[roi], z[roi])
            occupied[roi] |= height > threshold
    components, count = label(occupied)
    landmarks = []
    for i in range(1, count+1):
        ys, xs = np.where(components == i)
        if xs.min() == 0 or ys.min() == 0 or xs.max() == width-1 or ys.max() == width-1:
            continue
        if 100 <= len(xs) <= 260:
            landmarks.append([offsets[xs].mean(), offsets[ys].mean()])
    if len(landmarks) != 9:
        raise ValueError(f"Expected nine complete landmarks, found {len(landmarks)}")
    return np.array(landmarks)


def yaw_observation(parts, camera, yaw_deg):
    points = detect(parts, camera, yaw_deg=yaw_deg)
    points -= points.mean(axis=0)
    measured = points[:, 0] + 1j*points[:, 1]
    grid = np.array([x + 1j*z for x in (-.07, 0, .07) for z in (-.07, 0, .07)])
    match = abs(measured[:, None] - grid).argmin(axis=1)
    if len(set(match)) != len(grid):
        raise ValueError("Incomplete grid assignment near the selected yaw branch")
    correction = np.angle(np.vdot(measured, grid[match]))
    aligned = measured * np.exp(1j*correction)
    rms = []
    for turn in range(4):
        distances = abs((aligned * 1j**turn)[:, None] - grid)
        rms.append(float(1000*np.sqrt(np.mean(distances.min(axis=1)**2))))
    return dict(input_yaw_deg=yaw_deg, fitted_yaw_mod_90_deg=float(np.degrees(correction)),
                quarter_turn_rms_mm=rms)


def replay(geometry, evidence, *, yaw=False):
    hashes = json.loads((evidence / "workcell-web-400-ring-alignment.json").read_text())["sha256"]
    # Four CAD tray centers share the same nine-site pattern.
    centers = np.array([[x, -.62] for x in (.06, .33, .60, .87)])
    rows = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[name]:
            raise ValueError("Unexpected workcell geometry")
        parts = trimesh.load_scene(path, process=False).dump()
        if yaw:
            for angle in (8., 98.):
                rows.append(dict(mesh=name, **yaw_observation(parts, centers[3], angle)))
            continue
        for motion in ([0, 0], [7.3, -5.7], [-6.5, 4.1]):
            camera = centers[3] + np.array(motion)/1000
            points = detect(parts, camera)
            hypotheses = centers - points.mean(axis=0)
            centered = points - points.mean(axis=0)
            pattern = np.array([[x,z] for x in (-.07, 0, .07) for z in (-.07, 0, .07)])
            distances = np.linalg.norm(centered[:,None,:] - pattern, axis=2)
            if len(set(distances.argmin(axis=1))) != 9:
                raise ValueError("Landmarks do not uniquely match the local CAD pattern")
            rows.append(dict(mesh=name, motion_xz_mm=motion, landmarks=len(points),
                             local_error_mm=1000*np.linalg.norm(hypotheses[3]-camera),
                             pattern_rms_mm=1000*np.sqrt(np.mean(distances.min(axis=1)**2)),
                             camera_hypotheses_xz_m=hypotheses.tolist()))
    return dict(job=400, mesh_sha256=hashes, pitch_mm=2, image_width_px=106,
                height_threshold_m=.770, rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--yaw", action="store_true", help="Fit the centered grid at 8 and 98 degrees")
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence, yaw=args.yaw), indent=2, allow_nan=False))
